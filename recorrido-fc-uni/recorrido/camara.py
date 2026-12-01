"""Integracion con streamlit-webrtc: la camara es la del VISITANTE (navegador).

(En la demo del curso se usaba cv2.VideoCapture(0), que abre la camara del
servidor; al desplegar la app eso no sirve, por eso se usa WebRTC.)
"""
from __future__ import annotations

import threading
from collections import deque
from typing import Optional

import av
import streamlit as st
from streamlit_webrtc import VideoProcessorBase, WebRtcMode, webrtc_streamer

from .vision import DetectorGestos


class ProcesadorGestos(VideoProcessorBase):
    """Procesa cada cuadro de la camara y guarda los gestos confirmados en una cola."""

    def __init__(self):
        self.detector = DetectorGestos()
        self._cola: deque = deque(maxlen=8)
        self._lock = threading.Lock()

    def recv(self, frame: av.VideoFrame) -> av.VideoFrame:
        img = frame.to_ndarray(format="bgr24")
        img, _, evento = self.detector.procesar(img)
        if evento is not None:
            with self._lock:
                self._cola.append(evento)
        return av.VideoFrame.from_ndarray(img, format="bgr24")

    def tomar_evento(self) -> Optional[int]:
        with self._lock:
            return self._cola.popleft() if self._cola else None

    @property
    def gesto(self) -> Optional[int]:
        return self.detector.gesto

    def __del__(self):
        try:
            self.detector.cerrar()
        except Exception:
            pass


def configuracion_rtc() -> dict:
    """STUN de Google; si hay secretos [turn] (ver README) se agrega un servidor TURN."""
    servidores = [{"urls": ["stun:stun.l.google.com:19302"]}]
    try:
        turn = st.secrets["turn"]
        servidores.append(
            {"urls": list(turn["urls"]), "username": turn["username"], "credential": turn["credential"]}
        )
    except Exception:
        pass
    return {"iceServers": servidores}


def mostrar_camara():
    """Dibuja el widget de la camara y devuelve su contexto."""
    return webrtc_streamer(
        key="camara_gestos",
        mode=WebRtcMode.SENDRECV,
        video_processor_factory=ProcesadorGestos,
        rtc_configuration=configuracion_rtc(),
        media_stream_constraints={
            "video": {"width": {"ideal": 640}, "height": {"ideal": 480}, "frameRate": {"ideal": 15}},
            "audio": False,
        },
        async_processing=True,
    )
