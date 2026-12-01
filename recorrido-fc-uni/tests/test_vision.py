"""El detector real (MediaPipe) corre sobre un cuadro sin mano y dibuja el HUD."""
import numpy as np

from recorrido.vision import DetectorGestos


def test_sin_mano_no_hay_gesto_y_se_dibuja_el_hud():
    det = DetectorGestos()
    cuadro = np.zeros((480, 640, 3), np.uint8)
    img, gesto, evento = det.procesar(cuadro)
    assert img.shape == (480, 640, 3)
    assert gesto is None and evento is None and det.dedos is None
    assert img[10, 300].tolist() == [48, 27, 155]       # barra superior roja UNI (BGR)
    det.cerrar()
