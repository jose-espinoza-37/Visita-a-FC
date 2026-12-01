"""Reproductor del recorrido: encadena tramo -> panoramica y se puede pausar.

Es un componente de Streamlit en HTML puro (recorrido/frontend/index.html).
Los videos se sirven desde la carpeta static/ de la app.
"""
from __future__ import annotations

from pathlib import Path

import streamlit.components.v1 as components

_componente = components.declare_component(
    "reproductor_recorrido", path=str(Path(__file__).parent / "frontend")
)


def reproductor(playlist: list, token: int, pausado: bool = False, key: str = "reproductor"):
    """playlist: [{"src": url, "etiqueta": texto}, ...]; la ultima se repite en bucle.

    ``token`` cambia cuando hay que reiniciar la lista (navegar a otra estacion);
    ``pausado`` pausa/reanuda sin reiniciar.
    """
    return _componente(playlist=playlist, token=token, pausado=pausado, key=key, default=None)
