"""Logica pura de gestos: sin camara, sin MediaPipe, 100 % testeable.

Es la evolucion del conteo de dedos de la Semana 14 ("1 - Deteccion de manos"),
con dos mejoras para que funcione en una pagina web real:

* Independiente de la orientacion de la mano: en vez de comparar solo la
  coordenada ``y`` (que exige la mano vertical), mide distancias a la muneca.
* Independiente de que mano sea y del espejo: el pulgar se decide con
  distancias, no con la coordenada ``x`` (que cambia con mano izquierda/derecha).

Los indices son los de MediaPipe Hands (21 puntos):
0 muneca | pulgar 1-4 | indice 5-8 | medio 9-12 | anular 13-16 | menique 17-20
"""
from __future__ import annotations

import math
import time
from typing import Callable, Optional, Sequence

# --- Parametros ajustables (calibrar con tools/probar_gestos.py) -------------
FACTOR_DEDO = 1.15    # punta debe estar >15 % mas lejos de la muneca que la 2da falange
RATIO_PULGAR = 0.45   # distancia punta-pulgar a base del indice, relativa a la palma
RETENCION_S = 0.8     # segundos que hay que mantener un gesto para confirmarlo
ESPERA_S = 2.0        # segundos de bloqueo tras confirmar un gesto

# Indices MediaPipe
MUNECA = 0
PULGAR_IP, PULGAR_PUNTA = 3, 4
INDICE_MCP, MEDIO_MCP, MENIQUE_MCP = 5, 9, 17
# (articulacion PIP, punta) de indice, medio, anular y menique
DEDOS = ((6, 8), (10, 12), (14, 16), (18, 20))

PUNO = 0  # 0 dedos levantados = puno cerrado


def _dist(a, b, ancho: float, alto: float) -> float:
    """Distancia en pixeles entre dos landmarks normalizados (x, y en 0..1)."""
    return math.hypot((a.x - b.x) * ancho, (a.y - b.y) * alto)


def dedos_levantados(lm: Sequence, ancho: float = 1.0, alto: float = 1.0) -> tuple:
    """Devuelve (pulgar, indice, medio, anular, menique) como booleanos."""
    d = lambda i, j: _dist(lm[i], lm[j], ancho, alto)  # noqa: E731

    palma = d(MUNECA, MEDIO_MCP) or 1e-6
    pulgar = (
        d(PULGAR_PUNTA, INDICE_MCP) > RATIO_PULGAR * palma
        and d(PULGAR_PUNTA, MENIQUE_MCP) > d(PULGAR_IP, MENIQUE_MCP)
    )
    otros = tuple(d(punta, MUNECA) > FACTOR_DEDO * d(pip, MUNECA) for pip, punta in DEDOS)
    return (pulgar, *otros)


def contar_dedos(lm: Sequence, ancho: float = 1.0, alto: float = 1.0) -> int:
    """Cantidad de dedos levantados (0 a 5)."""
    return sum(dedos_levantados(lm, ancho, alto))


class ConfirmadorGestos:
    """Convierte lecturas ruidosas cuadro a cuadro en eventos confirmados.

    Un gesto solo se confirma si se mantiene ``retencion`` segundos seguidos.
    Tras confirmar, no se acepta otro durante ``espera`` segundos, y el mismo
    gesto no se repite hasta que la mano cambie o desaparezca (asi un puno
    sostenido no alterna pausa/reanudar sin parar).
    """

    def __init__(
        self,
        retencion: float = RETENCION_S,
        espera: float = ESPERA_S,
        reloj: Callable[[], float] = time.monotonic,
    ):
        self.retencion = retencion
        self.espera = espera
        self._reloj = reloj
        self._candidato: Optional[int] = None
        self._desde = 0.0
        self._bloqueado_hasta = 0.0
        self._ultimo_confirmado: Optional[int] = None

    def actualizar(self, gesto: Optional[int]) -> tuple:
        """Procesa una lectura. Devuelve (evento | None, progreso 0..1)."""
        ahora = self._reloj()

        if gesto is None:  # sin mano: reinicia todo
            self._candidato = None
            self._ultimo_confirmado = None
            return None, 0.0

        if gesto != self._ultimo_confirmado:  # cambio de gesto: se "libera" el anterior
            self._ultimo_confirmado = None

        if ahora < self._bloqueado_hasta:
            self._candidato = None
            return None, 0.0

        if gesto == self._ultimo_confirmado:  # mismo gesto aun sostenido
            return None, 0.0

        if gesto != self._candidato:
            self._candidato = gesto
            self._desde = ahora
            return None, 0.0

        progreso = min((ahora - self._desde) / self.retencion, 1.0)
        if progreso >= 1.0:
            self._bloqueado_hasta = ahora + self.espera
            self._ultimo_confirmado = gesto
            self._candidato = None
            return gesto, 1.0
        return None, progreso
