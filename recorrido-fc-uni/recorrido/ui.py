"""Piezas visuales: estilos, ruta del recorrido y guia de gestos."""
from __future__ import annotations

import streamlit as st

CSS = """
<style>
  .block-container { padding-top: 2.2rem; max-width: 1250px; }
  h1 { color: #9b1b30; letter-spacing: -0.5px; }
  .sub { color: #555; font-size: 1.05rem; margin-top: -0.6rem; }
  .ruta { display: flex; align-items: center; margin: .6rem 0 .4rem 0; }
  .nodo { width: 34px; height: 34px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
          font-weight: 700; border: 2px solid #c9c9c9; color: #888; background: #fff; flex: none; }
  .nodo.visto { background: #e6c3c9; border-color: #9b1b30; color: #9b1b30; }
  .nodo.actual { background: #9b1b30; border-color: #9b1b30; color: #fff; box-shadow: 0 0 0 5px rgba(155,27,48,.18); }
  .tramo { height: 3px; flex: 1; background: #d9d9d9; }
  .tramo.visto { background: #9b1b30; }
  .nombres { display: flex; justify-content: space-between; font-size: .78rem; color: #666; margin-bottom: .8rem; }
  .nombres span { width: 20%; text-align: center; }
  .ficha { background: #faf5f6; border-left: 5px solid #9b1b30; padding: 1rem 1.2rem; border-radius: 8px; }
  .ficha h3 { margin: 0 0 .3rem 0; color: #9b1b30; }
</style>
"""


def inyectar_css():
    st.markdown(CSS, unsafe_allow_html=True)


def ruta_html(total: int, actual: int, nombres: list) -> str:
    """Barra de progreso del recorrido: nodos numerados unidos por lineas."""
    piezas = []
    for n in range(1, total + 1):
        clase = "actual" if n == actual else ("visto" if n < actual else "")
        piezas.append(f'<div class="nodo {clase}">{n}</div>')
        if n < total:
            piezas.append(f'<div class="tramo {"visto" if n < actual else ""}"></div>')
    etiquetas = "".join(f"<span>{nombre}</span>" for nombre in nombres)
    return f'<div class="ruta">{"".join(piezas)}</div><div class="nombres">{etiquetas}</div>'


def ficha_html(titulo: str, descripcion: str, datos: list) -> str:
    items = "".join(f"<li>{d}</li>" for d in datos)
    lista = f"<ul>{items}</ul>" if items else ""
    return f'<div class="ficha"><h3>{titulo}</h3><p>{descripcion}</p>{lista}</div>'


def guia_gestos():
    st.markdown(
        """
| Gesto | Acción |
|:--|:--|
| ☝️ **1 dedo** | Ir a la estación 1 |
| ✌️ **2 dedos** | Ir a la estación 2 |
| 🤟 **3 dedos** | Ir a la estación 3 |
| 🖖 **4 dedos** | Ir a la estación 4 |
| 🖐️ **5 dedos** | Ir a la estación 5 |
| ✊ **Puño** | Pausar / reanudar |

Mantén el gesto **~1 segundo** hasta que se llene la barra verde.
        """
    )
