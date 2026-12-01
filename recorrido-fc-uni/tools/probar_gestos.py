"""Prueba y calibra los gestos con TU webcam, en una ventana de OpenCV (sin Streamlit).

Muestra la camara con los puntos de la mano, cuantos dedos detecta y cuales
(P I M A m = pulgar, indice, medio, anular, menique; en mayuscula = levantado).
Si un dedo se cuenta mal, ajusta FACTOR_DEDO o RATIO_PULGAR en recorrido/gestos.py.

Uso:  python tools/probar_gestos.py [--camara 0]       Salir: Q o ESC
"""
import argparse
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from recorrido.vision import DetectorGestos  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--camara", type=int, default=0, help="indice de la camara [0]")
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.camara)
    if not cap.isOpened():
        sys.exit(f"No se pudo abrir la camara {args.camara}. Prueba con --camara 1.")
    detector = DetectorGestos()
    print("Muestra la mano. Q o ESC para salir.")
    while True:
        ok, cuadro = cap.read()
        if not ok:
            break
        img, gesto, evento = detector.procesar(cuadro)
        if detector.dedos:
            etiqueta = " ".join(c.upper() if arriba else c.lower()
                                for c, arriba in zip("pimam", detector.dedos))
            cv2.putText(img, etiqueta, (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
        if evento is not None:
            print("EVENTO confirmado:", "PAUSA (puno)" if evento == 0 else f"ir a la estacion {evento}")
        cv2.imshow("Probar gestos (Q para salir)", img)
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            break
    cap.release()
    cv2.destroyAllWindows()
    detector.cerrar()


if __name__ == "__main__":
    main()
