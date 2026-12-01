"""Prueba de humo de la app Streamlit (sin navegador) con AppTest."""
import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def app():
    return AppTest.from_file("app.py", default_timeout=30).run()


def _boton(at, texto):
    return next(b for b in at.button if texto in b.label)


def test_inicio_sin_errores(app):
    assert not app.exception
    assert app.session_state.fase == "inicio"
    assert any("Comenzar" in b.label for b in app.button)


def test_comenzar_y_navegar(app):
    _boton(app, "Comenzar").click().run()
    assert not app.exception
    assert (app.session_state.fase, app.session_state.estacion) == ("tour", 1)

    _boton(app, "Siguiente").click().run()
    assert app.session_state.estacion == 2

    _boton(app, "4 · Labs").click().run()
    assert app.session_state.estacion == 4

    _boton(app, "Anterior").click().run()
    assert app.session_state.estacion == 3


def test_limites_de_navegacion(app):
    _boton(app, "Comenzar").click().run()
    assert _boton(app, "Anterior").disabled
    _boton(app, "5 · Biblioteca").click().run()
    assert _boton(app, "Siguiente").disabled


def test_pausar_reanudar_y_saltar_a_estacion(app):
    _boton(app, "Comenzar").click().run()
    _boton(app, "Pausar").click().run()
    assert app.session_state.pausado is True
    _boton(app, "Reanudar").click().run()
    assert app.session_state.pausado is False
    _boton(app, "3 · Aulas").click().run()
    assert app.session_state.estacion == 3
