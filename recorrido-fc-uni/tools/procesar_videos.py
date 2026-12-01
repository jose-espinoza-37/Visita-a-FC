"""Estabiliza (OpenCV) y comprime (ffmpeg) las grabaciones para la web.

Tecnica de estabilizacion (clasica, con lo visto en el curso: OpenCV):
  1. Se siguen puntos de la imagen entre cuadros (goodFeaturesToTrack + flujo
     optico de Lucas-Kanade) y se estima el movimiento de camara de cada cuadro
     (traslacion + rotacion) con estimateAffinePartial2D.
  2. Se acumula la trayectoria de la camara y se suaviza con un promedio movil.
  3. Cada cuadro se corrige con la diferencia (trayectoria suave - real) y se
     amplia un poco (zoom) para ocultar los bordes negros.
El resultado se envia directo a ffmpeg: H.264, sin audio, 1280 px de ancho
maximo, 30 fps y 'faststart' (listo para reproducir en el navegador).

USO
  # Un archivo:
  python tools/procesar_videos.py entrada.mp4 salida.mp4

  # Carpeta con las mejores tomas nombradas por codigo (R0..R4 y P1..P5):
  python tools/procesar_videos.py --carpeta videos_originales
  -> escribe en static/video/ con los nombres que pide data/estaciones.json.
  Si hay varias tomas del mismo codigo (R2_toma1.mp4, R2_toma2.mp4), deja una
  sola o agrega "_mejor" al nombre de la elegida (R2_toma2_mejor.mp4).

Requiere ffmpeg instalado y en el PATH.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from recorrido.estaciones import DIR_STATIC, cargar_tour  # noqa: E402

EXTENSIONES = {".mp4", ".mov", ".m4v", ".avi", ".mkv"}


# ------------------------------------------------------------ estabilizacion
def suavizar(curva: np.ndarray, radio: int) -> np.ndarray:
    """Promedio movil por columna, con bordes replicados."""
    if radio <= 0:
        return curva.copy()
    k = 2 * radio + 1
    pad = np.pad(curva, ((radio, radio), (0, 0)), mode="edge")
    nucleo = np.ones(k) / k
    return np.column_stack([np.convolve(pad[:, i], nucleo, mode="valid") for i in range(curva.shape[1])])


def estimar_movimiento(ruta: str, escala: float = 0.5) -> np.ndarray:
    """Movimiento de camara entre cuadros consecutivos: filas (dx, dy, dangulo) en px del original."""
    cap = cv2.VideoCapture(ruta)
    ok, previo = cap.read()
    if not ok:
        raise RuntimeError(f"No se pudo leer {ruta}")
    reducir = lambda im: cv2.cvtColor(cv2.resize(im, None, fx=escala, fy=escala), cv2.COLOR_BGR2GRAY)  # noqa: E731
    gris_prev = reducir(previo)
    movimientos = []
    while True:
        ok, cuadro = cap.read()
        if not ok:
            break
        gris = reducir(cuadro)
        dx = dy = da = 0.0
        puntos = cv2.goodFeaturesToTrack(gris_prev, maxCorners=200, qualityLevel=0.01, minDistance=20, blockSize=3)
        if puntos is not None:
            sig, estado, _ = cv2.calcOpticalFlowPyrLK(gris_prev, gris, puntos, None)
            buenos = estado.flatten() == 1
            if buenos.sum() >= 10:
                m, _ = cv2.estimateAffinePartial2D(puntos[buenos], sig[buenos])
                if m is not None:
                    dx, dy = m[0, 2] / escala, m[1, 2] / escala
                    da = float(np.arctan2(m[1, 0], m[0, 0]))
        movimientos.append((dx, dy, da))
        gris_prev = gris
    cap.release()
    return np.array(movimientos, dtype=np.float64).reshape(-1, 3)


def correcciones(movimientos: np.ndarray, radio: int) -> np.ndarray:
    """Correccion absoluta por cuadro: lleva la posicion real (trayectoria) a la suavizada."""
    trayectoria = np.cumsum(movimientos, axis=0)
    return suavizar(trayectoria, radio) - trayectoria


def matriz(dx, dy, da, ancho, alto, zoom) -> np.ndarray:
    """Matriz afin 2x3: correccion (rotacion + traslacion) seguida de zoom centrado."""
    c, s = np.cos(da), np.sin(da)
    corr = np.array([[c, -s, dx], [s, c, dy], [0, 0, 1]])
    cx, cy = ancho / 2, alto / 2
    z = np.array([[zoom, 0, cx - zoom * cx], [0, zoom, cy - zoom * cy], [0, 0, 1]])
    return (z @ corr)[:2]


# ------------------------------------------------------------------- ffmpeg
def abrir_ffmpeg(destino: Path, ancho, alto, fps_entrada, args, entrada_pipe: bool):
    filtro = f"scale='min({args.ancho},iw)':-2,fps={args.fps}"
    base = ["ffmpeg", "-y", "-loglevel", "error"]
    if entrada_pipe:
        base += ["-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ancho}x{alto}", "-r", f"{fps_entrada}", "-i", "-"]
    return base, filtro


def codificar(entrada: Path, destino: Path, args) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(entrada))
    ancho = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    alto = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    cap.release()

    cierre = ["-an", "-c:v", "libx264", "-preset", "slow", "-crf", str(args.crf),
              "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destino)]

    if args.sin_estabilizar:                       # solo comprimir
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(entrada),
               "-vf", f"scale='min({args.ancho},iw)':-2,fps={args.fps}"] + cierre
        subprocess.run(cmd, check=True)
        return

    print("   analizando movimiento de camara…")
    mov = estimar_movimiento(str(entrada))
    corr = correcciones(mov, args.radio)

    base, filtro = abrir_ffmpeg(destino, ancho, alto, fps, args, entrada_pipe=True)
    proc = subprocess.Popen(base + ["-vf", filtro] + cierre, stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(str(entrada))
    i = -1
    while True:
        ok, cuadro = cap.read()
        if not ok:
            break
        if i >= 0 and i < len(corr):               # el cuadro 0 queda igual; el i+1 usa corr[i]
            dx, dy, da = corr[i]
            cuadro = cv2.warpAffine(cuadro, matriz(dx, dy, da, ancho, alto, args.zoom), (ancho, alto),
                                    flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        else:
            cuadro = cv2.warpAffine(cuadro, matriz(0, 0, 0, ancho, alto, args.zoom), (ancho, alto))
        proc.stdin.write(cuadro.tobytes())
        i += 1
    cap.release()
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg fallo al codificar el video")


# -------------------------------------------------------------------- lotes
def mapa_codigos() -> dict:
    """{'R0': static/video/r0_...mp4, ..., 'P1': ...} segun data/estaciones.json."""
    destinos = {}
    for est in cargar_tour().estaciones:
        destinos[f"R{est.id - 1}"] = DIR_STATIC / est.tramo
        destinos[f"P{est.id}"] = DIR_STATIC / est.panoramica
    return destinos


def procesar_carpeta(carpeta: Path, args) -> None:
    destinos = mapa_codigos()
    candidatos = {}
    for archivo in sorted(carpeta.iterdir()):
        if archivo.suffix.lower() not in EXTENSIONES:
            continue
        m = re.match(r"^([RP]\d)(?:[^A-Za-z0-9]|$)", archivo.stem, re.IGNORECASE)
        if m and m.group(1).upper() in destinos:
            candidatos.setdefault(m.group(1).upper(), []).append(archivo)

    faltan = [c for c in destinos if c not in candidatos]
    if faltan:
        print(f"Sin video para: {', '.join(faltan)} (se dejan los que ya hay en static/video)")

    for codigo in destinos:
        archivos = candidatos.get(codigo)
        if not archivos:
            continue
        if len(archivos) > 1:
            mejores = [a for a in archivos if a.stem.lower().endswith("_mejor")]
            if len(mejores) != 1:
                print(f"[{codigo}] hay {len(archivos)} tomas: deja una sola o marca una con '_mejor' -> se omite")
                continue
            archivos = mejores
        print(f"[{codigo}] {archivos[0].name} -> {destinos[codigo].relative_to(RAIZ)}")
        codificar(archivos[0], destinos[codigo], args)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", nargs="?", help="video de entrada (modo archivo)")
    ap.add_argument("salida", nargs="?", help="video de salida (modo archivo)")
    ap.add_argument("--carpeta", help="carpeta con tomas nombradas R0..R4 / P1..P5 (modo lote)")
    ap.add_argument("--radio", type=int, default=30, help="suavizado en cuadros (mas = mas estable, menos fiel) [30]")
    ap.add_argument("--zoom", type=float, default=1.08, help="ampliacion para ocultar bordes [1.08]")
    ap.add_argument("--crf", type=int, default=26, help="calidad H.264 (menor = mejor y mas pesado) [26]")
    ap.add_argument("--ancho", type=int, default=1280, help="ancho maximo de salida [1280]")
    ap.add_argument("--fps", type=int, default=30, help="cuadros por segundo de salida [30]")
    ap.add_argument("--sin-estabilizar", action="store_true", help="solo comprimir")
    args = ap.parse_args()

    if shutil.which("ffmpeg") is None:
        sys.exit("Falta ffmpeg. Instalalo (https://ffmpeg.org) y vuelve a intentar.")
    if args.carpeta:
        procesar_carpeta(Path(args.carpeta), args)
    elif args.entrada and args.salida:
        codificar(Path(args.entrada), Path(args.salida), args)
    else:
        ap.error("indica 'entrada salida' o --carpeta")
    print("Listo.")


if __name__ == "__main__":
    main()
