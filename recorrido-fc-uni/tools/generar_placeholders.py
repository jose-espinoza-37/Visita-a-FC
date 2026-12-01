"""Genera videos de RELLENO para probar la app antes de tener las grabaciones reales.

Crea, en static/video/, un tramo (pasillo en perspectiva avanzando) y una
panoramica (fachada de edificios girando) por cada estacion de data/estaciones.json,
con los mismos nombres de archivo que luego tendran los videos reales.
Los videos reales se reemplazan con tools/procesar_videos.py.

Uso:  python tools/generar_placeholders.py            (no pisa los que ya existan)
      python tools/generar_placeholders.py --forzar   (sobrescribe todo)
"""
import argparse
import math
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from recorrido.estaciones import DIR_STATIC, cargar_tour  # noqa: E402

W, H, FPS = 640, 360, 24
PALETA = [(176, 60, 70), (60, 120, 170), (70, 150, 110), (150, 110, 60), (120, 80, 160)]  # RGB por estacion


def fuente(tam):
    for ruta in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(ruta, tam)
        except OSError:
            continue
    return ImageFont.load_default(size=tam)


def texto(frame_bgr, lineas):
    """Dibuja texto con acentos (cv2.putText no los soporta) usando PIL."""
    img = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(img)
    y = 14
    for contenido, tam, relleno in lineas:
        f = fuente(tam)
        ancho = d.textlength(contenido, font=f)
        d.rectangle([14, y - 4, 14 + ancho + 12, y + tam + 4], fill=(0, 0, 0, 160))
        d.text((20, y), contenido, font=f, fill=relleno)
        y += tam + 12
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def cuadro_tramo(t, color, rotulos):
    """Pasillo en perspectiva: las lineas del piso avanzan hacia el espectador."""
    r, g, b = color
    img = np.zeros((H, W, 3), np.uint8)
    horizonte = int(H * 0.45)
    img[:horizonte] = (b // 3, g // 3, r // 3)
    img[horizonte:] = (b // 2 + 30, g // 2 + 30, r // 2 + 30)
    vx = W // 2 + int(10 * math.sin(t * 2))          # leve balanceo, como camara en mano
    for x in range(-W, 2 * W, 140):                  # lineas que convergen al punto de fuga
        cv2.line(img, (vx, horizonte), (x, H), (255, 255, 255), 1, cv2.LINE_AA)
    for k in range(10):                              # franjas del piso que avanzan
        f = ((k + t * 1.6) % 10) / 10
        y = int(horizonte + (H - horizonte) * f ** 2)
        cv2.line(img, (0, y), (W, y), (255, 255, 255), 1, cv2.LINE_AA)
    cv2.rectangle(img, (vx - 60, horizonte - 70), (vx + 60, horizonte), (30, 30, 30), -1)  # puerta al fondo
    return texto(img, rotulos)


def cuadro_pano(t, color, rotulos):
    """Edificios de fondo desplazandose lateralmente (giro en el sitio)."""
    r, g, b = color
    img = np.full((H, W, 3), (b // 3 + 40, g // 3 + 40, r // 3 + 40), np.uint8)
    desplaz = int(t * 70)
    for i in range(-2, 14):
        x = i * 110 - desplaz % 110
        alto = 120 + ((i + desplaz // 110) * 37) % 110
        cv2.rectangle(img, (x, H - alto - 40), (x + 90, H - 40), (b // 2 + 50, g // 2 + 50, r // 2 + 50), -1)
        for fila in range(3):
            for col in range(2):
                cv2.rectangle(img, (x + 12 + col * 36, H - alto - 25 + fila * 34),
                              (x + 34 + col * 36, H - alto - 5 + fila * 34), (220, 230, 240), -1)
    cv2.rectangle(img, (0, H - 40), (W, H), (40, 40, 40), -1)
    return texto(img, rotulos)


def escribir(destino: Path, fabrica, segundos: float):
    destino.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destino)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(segundos * FPS)):
        proc.stdin.write(fabrica(i / FPS).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg fallo al crear {destino}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--forzar", action="store_true", help="sobrescribir videos existentes")
    args = ap.parse_args()
    if shutil.which("ffmpeg") is None:
        sys.exit("Falta ffmpeg. Instalalo (https://ffmpeg.org) y vuelve a intentar.")

    tour = cargar_tour()
    for est in tour.estaciones:
        color = PALETA[(est.id - 1) % len(PALETA)]
        plan = [
            (est.tramo, cuadro_tramo, 6.0, [(f"RELLENO · Tramo R{est.id - 1}", 26, (255, 255, 255)),
                                            (f"Rumbo a: {est.nombre}", 22, (255, 220, 120))]),
            (est.panoramica, cuadro_pano, 6.0, [(f"RELLENO · Panorámica P{est.id}", 26, (255, 255, 255)),
                                                (est.nombre, 22, (255, 220, 120))]),
        ]
        for archivo, fabrica, seg, rotulos in plan:
            destino = DIR_STATIC / archivo
            if destino.exists() and not args.forzar:
                print(f"  = ya existe  {archivo}")
                continue
            escribir(destino, lambda t, f=fabrica, c=color, r=rotulos: f(t, c, r), seg)
            print(f"  + creado     {archivo}  ({destino.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
