"""Deteccion de gestos con MediaPipe Hands sobre un cuadro BGR de OpenCV.

La usan tanto la app web (via streamlit-webrtc) como tools/probar_gestos.py.
Es la misma tecnica de la Semana 14: MediaPipe Hands + conteo de dedos.
"""
from __future__ import annotations

import threading
from typing import Optional

import cv2

from .gestos import PUNO, ConfirmadorGestos, dedos_levantados

ROJO_UNI = (48, 27, 155)   # BGR de #9b1b30
BLANCO = (255, 255, 255)


class DetectorGestos:
    def __init__(self, retencion: float = 0.8, espera: float = 2.0):
        import mediapipe as mp  # import tardio: la app arranca sin cargar MediaPipe

        self._hands_mod = mp.solutions.hands
        self._dibujo = mp.solutions.drawing_utils
        self._manos = self._hands_mod.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=0,          # el modelo ligero: suficiente y rapido en CPU
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5,
        )
        self._lock = threading.Lock()
        self.confirmador = ConfirmadorGestos(retencion, espera)
        self.gesto: Optional[int] = None
        self.dedos: Optional[tuple] = None   # (pulgar, indice, medio, anular, menique)
        self.progreso = 0.0

    def procesar(self, bgr, espejo: bool = True):
        """Devuelve (cuadro_dibujado, gesto | None, evento_confirmado | None)."""
        if espejo:                       # vista "selfie": mover la mano a la derecha se ve a la derecha
            bgr = cv2.flip(bgr, 1)
        alto, ancho = bgr.shape[:2]

        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        with self._lock:
            resultado = self._manos.process(rgb)

        gesto = None
        self.dedos = None
        if resultado.multi_hand_landmarks:
            mano = resultado.multi_hand_landmarks[0]
            self.dedos = dedos_levantados(mano.landmark, ancho, alto)
            gesto = sum(self.dedos)
            self._dibujo.draw_landmarks(bgr, mano, self._hands_mod.HAND_CONNECTIONS)

        evento, progreso = self.confirmador.actualizar(gesto)
        self.gesto, self.progreso = gesto, progreso
        self._hud(bgr, gesto, progreso)
        return bgr, gesto, evento

    @staticmethod
    def _hud(img, gesto, progreso):
        alto, ancho = img.shape[:2]
        if gesto is None:
            texto = "Muestra tu mano"
        elif gesto == PUNO:
            texto = "Puno = pausa"
        else:
            texto = f"{gesto} dedo(s) = estacion {gesto}"
        cv2.rectangle(img, (0, 0), (ancho, 34), ROJO_UNI, -1)
        cv2.putText(img, texto, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, BLANCO, 2, cv2.LINE_AA)
        if progreso > 0:                 # barra de "mantenlo para confirmar"
            cv2.rectangle(img, (0, alto - 14), (int(ancho * progreso), alto), (60, 200, 90), -1)

    def cerrar(self):
        self._manos.close()
