from __future__ import annotations

from pathlib import Path

import streamlit.components.v1 as components

_componente = components.declare_component(
    "reproductor_recorrido", path=str(Path(__file__).parent / "frontend")
)


def reproductor(playlist: list, token: int, pausado: bool = False, key: str = "reproductor"):
    return _componente(playlist=playlist, token=token, pausado=pausado, key=key, default=None)
