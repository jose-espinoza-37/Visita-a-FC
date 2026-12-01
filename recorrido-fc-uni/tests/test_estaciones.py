"""Valida que data/estaciones.json y los archivos de static/ sean coherentes."""
from recorrido.estaciones import DIR_STATIC, cargar_tour


def test_hay_cinco_estaciones_numeradas():
    tour = cargar_tour()
    assert len(tour) == 5                      # 1 a 5 dedos
    assert [e.id for e in tour.estaciones] == [1, 2, 3, 4, 5]


def test_archivos_de_video_existen_y_no_se_repiten():
    tour = cargar_tour()
    archivos = [a for e in tour.estaciones for a in e.archivos()]
    assert len(archivos) == len(set(archivos)) == 10
    for e in tour.estaciones:
        assert e.faltantes() == [], f"faltan videos de {e.nombre}"


def test_portada_existe():
    assert (DIR_STATIC / cargar_tour().portada).is_file()
