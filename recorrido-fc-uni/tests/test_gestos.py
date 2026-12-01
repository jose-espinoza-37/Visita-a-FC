"""Pruebas de la logica de gestos con manos sinteticas (sin camara)."""
import math
from collections import namedtuple

import pytest

from recorrido.gestos import ConfirmadorGestos, contar_dedos, dedos_levantados

P = namedtuple("P", "x y")

# Mano "derecha" vertical en coordenadas locales (x derecha, y arriba), muneca en (0, 0)
_MCP = {"indice": (-0.06, 0.27), "medio": (0.0, 0.28), "anular": (0.06, 0.27), "menique": (0.11, 0.24)}


def _dedo(mcp, extendido):
    x, y = mcp
    if extendido:
        return [(x, y), (x, y + 0.11), (x, y + 0.17), (x, y + 0.22)]
    return [(x, y), (x, y + 0.10), (x, y + 0.06), (x, y + 0.00)]


def mano_local(pulgar, indice, medio, anular, menique):
    pts = [(0.0, 0.0)]
    if pulgar:
        pts += [(-0.06, 0.06), (-0.12, 0.12), (-0.17, 0.18), (-0.21, 0.23)]
    else:  # plegado sobre la palma
        pts += [(-0.06, 0.06), (-0.09, 0.10), (-0.07, 0.16), (-0.01, 0.22)]
    for nombre, ext in zip(("indice", "medio", "anular", "menique"), (indice, medio, anular, menique)):
        pts += _dedo(_MCP[nombre], ext)
    assert len(pts) == 21
    return pts


def a_imagen(pts, angulo_grados=0.0, espejo=False, ancho=640, alto=480):
    """Rota, espeja y ubica la mano en una imagen; devuelve landmarks normalizados."""
    a = math.radians(angulo_grados)
    out = []
    for x, y in pts:
        if espejo:
            x = -x
        xr = x * math.cos(a) - y * math.sin(a)
        yr = x * math.sin(a) + y * math.cos(a)
        px, py = 0.5 * ancho + xr * alto, 0.8 * alto - yr * alto  # y de imagen crece hacia abajo
        out.append(P(px / ancho, py / alto))
    return out


CASOS = {
    0: (0, 0, 0, 0, 0),
    1: (0, 1, 0, 0, 0),
    2: (0, 1, 1, 0, 0),
    3: (0, 1, 1, 1, 0),
    4: (0, 1, 1, 1, 1),
    5: (1, 1, 1, 1, 1),
}


@pytest.mark.parametrize("esperado,forma", CASOS.items())
@pytest.mark.parametrize("angulo", [0, 20, -25, 90, 180])
@pytest.mark.parametrize("espejo", [False, True])
def test_conteo_independiente_de_orientacion_y_mano(esperado, forma, angulo, espejo):
    lm = a_imagen(mano_local(*forma), angulo, espejo)
    assert contar_dedos(lm, 640, 480) == esperado


def test_pulgar_solo_cuenta_uno():
    lm = a_imagen(mano_local(1, 0, 0, 0, 0))
    assert dedos_levantados(lm, 640, 480) == (True, False, False, False, False)


def test_mano_degenerada_no_falla():
    lm = [P(0.5, 0.5)] * 21
    assert contar_dedos(lm, 640, 480) in range(0, 6)


# --- ConfirmadorGestos -------------------------------------------------------
class Reloj:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t

    def avanzar(self, s):
        self.t += s


def _confirmador():
    r = Reloj()
    return ConfirmadorGestos(retencion=0.8, espera=2.0, reloj=r), r


def test_confirma_tras_mantener_el_gesto():
    c, r = _confirmador()
    assert c.actualizar(3) == (None, 0.0)       # empieza a contar
    r.avanzar(0.4)
    ev, prog = c.actualizar(3)
    assert ev is None and 0.4 < prog < 0.6
    r.avanzar(0.5)
    assert c.actualizar(3) == (3, 1.0)


def test_no_confirma_si_el_gesto_cambia():
    c, r = _confirmador()
    c.actualizar(2)
    r.avanzar(0.7)
    assert c.actualizar(3)[0] is None           # cambio: reinicia
    r.avanzar(0.7)
    assert c.actualizar(3)[0] is None


def test_sin_mano_reinicia():
    c, r = _confirmador()
    c.actualizar(4)
    r.avanzar(0.7)
    c.actualizar(None)
    r.avanzar(0.2)
    assert c.actualizar(4)[0] is None


def test_espera_entre_eventos():
    c, r = _confirmador()
    c.actualizar(1); r.avanzar(0.9)
    assert c.actualizar(1)[0] == 1
    # dentro del bloqueo no se acepta otro gesto
    r.avanzar(0.1); c.actualizar(2)
    r.avanzar(0.9)
    assert c.actualizar(2)[0] is None
    # pasado el bloqueo si
    r.avanzar(1.5); c.actualizar(2)
    r.avanzar(0.9)
    assert c.actualizar(2)[0] == 2


def test_puno_sostenido_no_se_repite():
    c, r = _confirmador()
    c.actualizar(0); r.avanzar(0.9)
    assert c.actualizar(0)[0] == 0
    for _ in range(40):                          # sigue con el puno cerrado 10 s
        r.avanzar(0.25)
        assert c.actualizar(0)[0] is None
    c.actualizar(None)                           # baja la mano
    c.actualizar(0); r.avanzar(0.9)
    assert c.actualizar(0)[0] == 0               # ahora si, de nuevo
