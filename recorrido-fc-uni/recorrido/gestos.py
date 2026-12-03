from __future__ import annotations

import math
import time
from typing import Callable, Optional, Sequence

FACTOR_DEDO = 1.15   
RATIO_PULGAR = 0.45   
RETENCION_S = 0.8    
ESPERA_S = 2.0        


MUNECA = 0
PULGAR_IP, PULGAR_PUNTA = 3, 4
INDICE_MCP, MEDIO_MCP, MENIQUE_MCP = 5, 9, 17

DEDOS = ((6, 8), (10, 12), (14, 16), (18, 20))

PUNO = 0 


def _dist(a, b, ancho: float, alto: float) -> float:
    """Distancia en pixeles entre dos landmarks normalizados (x, y en 0..1)."""
    return math.hypot((a.x - b.x) * ancho, (a.y - b.y) * alto)


def dedos_levantados(lm: Sequence, ancho: float = 1.0, alto: float = 1.0) -> tuple:
    d = lambda i, j: _dist(lm[i], lm[j], ancho, alto)  

    palma = d(MUNECA, MEDIO_MCP) or 1e-6
    pulgar = (
        d(PULGAR_PUNTA, INDICE_MCP) > RATIO_PULGAR * palma
        and d(PULGAR_PUNTA, MENIQUE_MCP) > d(PULGAR_IP, MENIQUE_MCP)
    )
    otros = tuple(d(punta, MUNECA) > FACTOR_DEDO * d(pip, MUNECA) for pip, punta in DEDOS)
    return (pulgar, *otros)


def contar_dedos(lm: Sequence, ancho: float = 1.0, alto: float = 1.0) -> int:
    return sum(dedos_levantados(lm, ancho, alto))


class ConfirmadorGestos:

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
