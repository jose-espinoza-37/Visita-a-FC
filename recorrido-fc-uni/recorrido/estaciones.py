"""Carga de las estaciones del recorrido desde data/estaciones.json."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_STATIC = RAIZ / "static"
URL_STATIC = "/app/static"          # Streamlit sirve la carpeta static/ en esta ruta
ARCHIVO = RAIZ / "data" / "estaciones.json"


@dataclass
class Estacion:
    id: int
    nombre: str
    corto: str
    tramo: str                       # video del trayecto HASTA esta estacion
    panoramica: str                  # video parado en la estacion (en bucle)
    descripcion: str
    datos: list = field(default_factory=list)

    def url(self, archivo: str) -> str:
        return f"{URL_STATIC}/{archivo}"

    def archivos(self) -> list:
        return [self.tramo, self.panoramica]

    def faltantes(self) -> list:
        return [a for a in self.archivos() if not (DIR_STATIC / a).is_file()]


@dataclass
class Tour:
    titulo: str
    subtitulo: str
    intro: str
    portada: str
    creditos_portada: str
    integrantes: list
    estaciones: list

    def __len__(self):
        return len(self.estaciones)

    def estacion(self, n: int) -> Estacion:
        return self.estaciones[n - 1]


def cargar_tour(ruta: Path = ARCHIVO) -> Tour:
    datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    estaciones = [Estacion(**e) for e in datos["estaciones"]]
    for i, e in enumerate(estaciones, start=1):
        if e.id != i:
            raise ValueError(f"Las estaciones deben estar numeradas 1..N en orden (fallo en {e.nombre!r})")
    return Tour(
        titulo=datos["titulo"],
        subtitulo=datos["subtitulo"],
        intro=datos["intro"],
        portada=datos["portada"],
        creditos_portada=datos.get("creditos_portada", ""),
        integrantes=datos.get("integrantes", []),
        estaciones=estaciones,
    )
