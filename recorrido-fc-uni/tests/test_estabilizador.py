"""El estimador de movimiento de camara debe recuperar el temblor inyectado."""
import importlib.util
import sys
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("procesar_videos", RAIZ / "tools" / "procesar_videos.py")
pv = importlib.util.module_from_spec(spec)
sys.modules["procesar_videos"] = pv
spec.loader.exec_module(pv)


def _video_con_temblor(ruta, n=40):
    rng = np.random.default_rng(3)
    base = cv2.imread(str(RAIZ / "static" / "img" / "portada.jpg"))
    base = cv2.resize(base, (1100, 800))
    W, H = 640, 360
    desplaz = np.round(rng.normal(0, 5, (n, 2))).astype(int)      # px enteros -> verdad conocida
    w = cv2.VideoWriter(str(ruta), cv2.VideoWriter_fourcc(*"MJPG"), 30, (W, H))
    for dx, dy in desplaz:
        w.write(base[200 + dy:200 + dy + H, 200 + dx:200 + dx + W])
    w.release()
    return desplaz


def test_estimar_movimiento_recupera_el_temblor(tmp_path):
    ruta = tmp_path / "t.avi"
    desplaz = _video_con_temblor(ruta)
    mov = pv.estimar_movimiento(str(ruta))
    # el contenido se mueve al reves que la camara: mov = -(d[i+1] - d[i])
    esperado = -np.diff(desplaz, axis=0)
    error = np.abs(mov[:, :2] - esperado)
    assert mov.shape == (len(desplaz) - 1, 3)
    assert np.median(error) < 0.7


def test_suavizar_reduce_la_variacion():
    rng = np.random.default_rng(0)
    curva = np.cumsum(rng.normal(0, 3, (200, 3)), axis=0)
    assert np.diff(pv.suavizar(curva, 15), axis=0).std() < 0.4 * np.diff(curva, axis=0).std()
    assert np.allclose(pv.suavizar(curva, 0), curva)


def test_correcciones_llevan_la_trayectoria_a_la_suavizada():
    rng = np.random.default_rng(1)
    mov = rng.normal(0, 4, (100, 3))
    traj = np.cumsum(mov, axis=0)
    assert np.allclose(traj + pv.correcciones(mov, 20), pv.suavizar(traj, 20))


# --- modo por lotes ----------------------------------------------------------
import argparse
import shutil

import pytest


def _args():
    return argparse.Namespace(radio=10, zoom=1.05, crf=30, ancho=320, fps=24, sin_estabilizar=False)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="requiere ffmpeg")
def test_procesar_carpeta_elige_toma_y_escribe_destino(tmp_path, monkeypatch):
    entrada = tmp_path / "originales"
    entrada.mkdir()
    _video_con_temblor(entrada / "R2_toma1.avi", n=20)
    _video_con_temblor(entrada / "R2_toma2_mejor.avi", n=20)    # esta es la elegida
    _video_con_temblor(entrada / "P4_toma1.avi", n=20)
    _video_con_temblor(entrada / "P4_toma2.avi", n=20)          # ambiguo: se omite
    destinos = {"R2": tmp_path / "out" / "r2.mp4", "P4": tmp_path / "out" / "p4.mp4"}
    monkeypatch.setattr(pv, "mapa_codigos", lambda: destinos)
    monkeypatch.setattr(pv, "RAIZ", tmp_path)

    pv.procesar_carpeta(entrada, _args())

    assert destinos["R2"].is_file() and destinos["R2"].stat().st_size > 0
    assert not destinos["P4"].exists()
    cap = cv2.VideoCapture(str(destinos["R2"]))
    ok, cuadro = cap.read()
    assert ok and cuadro.shape[1] == 320                       # reescalado al ancho pedido
    assert round(cap.get(cv2.CAP_PROP_FPS)) == 24
