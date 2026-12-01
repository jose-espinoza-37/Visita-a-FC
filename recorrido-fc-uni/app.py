"""Recorrido virtual de la Facultad de Ciencias (UNI) controlado con gestos.

Ejecutar:  streamlit run app.py
"""
import streamlit as st

from recorrido import ui
from recorrido.estaciones import DIR_STATIC, cargar_tour
from recorrido.reproductor import reproductor

st.set_page_config(page_title="Recorrido virtual · FC UNI", page_icon="🔬", layout="wide")
ui.inyectar_css()

tour = cargar_tour()
ss = st.session_state
ss.setdefault("fase", "inicio")      # "inicio" | "tour"
ss.setdefault("estacion", 1)
ss.setdefault("token", 0)            # cambia al navegar: reinicia el reproductor
ss.setdefault("pausado", False)
ss.setdefault("aviso", None)


# ---------------------------------------------------------------- navegacion
def ir_a(n: int):
    ss.fase = "tour"
    ss.estacion = max(1, min(len(tour), int(n)))
    ss.token += 1
    ss.pausado = False


def alternar_pausa():
    ss.pausado = not ss.pausado


def repetir():
    ss.token += 1
    ss.pausado = False


def al_inicio():
    ss.fase = "inicio"
    ss.pausado = False


def aplicar_gesto(gesto: int):
    """0 dedos (puño) = pausa; 1..N dedos = ir a esa estación."""
    if gesto == 0:
        alternar_pausa()
        ss.aviso = "✊ Puño: " + ("en pausa" if ss.pausado else "reanudado")
    else:
        ir_a(gesto)
        ss.aviso = f"🖐️ {gesto} dedo(s) → {tour.estacion(ss.estacion).nombre}"


# ------------------------------------------------------------------- gestos
@st.fragment(run_every=0.4)
def sondear_gestos(ctx):
    """Cada 0,4 s lee los gestos confirmados por el procesador de la cámara."""
    procesador = ctx.video_processor
    if procesador is None:
        st.caption("Iniciando cámara…")
        return
    evento = procesador.tomar_evento()
    if evento is not None:
        aplicar_gesto(evento)
        st.rerun()                   # rerun completo: actualiza video y ficha
    g = procesador.gesto
    st.caption("🖐️ Detectado: " + ("—" if g is None else f"{g} dedo(s)"))


def panel_gestos():
    from recorrido.camara import mostrar_camara   # import tardío: carga MediaPipe solo si se usa

    ctx = mostrar_camara()
    if ctx.state.playing:
        sondear_gestos(ctx)
    else:
        st.info("Pulsa **START**, permite la cámara y muestra tu mano.")
    with st.expander("Guía de gestos"):
        ui.guia_gestos()


# -------------------------------------------------------------------- vistas
def vista_inicio():
    st.title(tour.titulo)
    st.markdown(f'<p class="sub">{tour.subtitulo}</p>', unsafe_allow_html=True)
    izq, der = st.columns([3, 2], gap="large")
    with izq:
        portada = DIR_STATIC / tour.portada
        if portada.is_file():
            st.image(str(portada), caption=tour.creditos_portada, width="stretch")
    with der:
        st.write(tour.intro)
        st.button("▶ Comenzar recorrido", type="primary", width="stretch", on_click=ir_a, args=(1,))
        with st.expander("🖐️ Cómo usar los gestos"):
            ui.guia_gestos()
        with st.expander("ℹ️ Acerca del proyecto"):
            st.markdown(
                "Proyecto académico hecho con **Python**, **Streamlit**, **MediaPipe Hands** y **OpenCV**. "
                "La cámara solo se usa para detectar la mano en tu navegador; no se guarda ninguna imagen."
            )
            if tour.integrantes:
                st.markdown("**Integrantes:** " + ", ".join(tour.integrantes))


def vista_tour():
    n = ss.estacion
    est = tour.estacion(n)

    st.markdown(f"### 🔬 {tour.titulo}")
    if ss.aviso:
        st.toast(ss.aviso)
        ss.aviso = None

    col_video, col_info = st.columns([3, 2], gap="large")

    with col_video:
        st.markdown(ui.ruta_html(len(tour), n, [e.corto for e in tour.estaciones]), unsafe_allow_html=True)
        faltan = est.faltantes()
        if faltan:
            st.warning("Faltan videos: " + ", ".join(f"`static/{f}`" for f in faltan))
        reproductor(
            playlist=[
                {"src": est.url(est.tramo), "etiqueta": f"🚶 Rumbo a: {est.nombre}"},
                {"src": est.url(est.panoramica), "etiqueta": f"📍 {est.nombre}"},
            ],
            token=ss.token,
            pausado=ss.pausado,
        )

        c = st.columns(4)
        c[0].button("⏮ Anterior", on_click=ir_a, args=(n - 1,), disabled=n <= 1, width="stretch")
        c[1].button("▶ Reanudar" if ss.pausado else "⏸ Pausar", on_click=alternar_pausa, width="stretch")
        c[2].button("🔁 Repetir", on_click=repetir, width="stretch")
        c[3].button("⏭ Siguiente", on_click=ir_a, args=(n + 1,), disabled=n >= len(tour), width="stretch")

        e = st.columns(len(tour))
        for i, estacion in enumerate(tour.estaciones, start=1):
            e[i - 1].button(
                f"{i} · {estacion.corto}",
                key=f"est_{i}",
                type="primary" if i == n else "secondary",
                on_click=ir_a,
                args=(i,),
                width="stretch",
            )

    with col_info:
        st.markdown(ui.ficha_html(est.nombre, est.descripcion, est.datos), unsafe_allow_html=True)
        st.write("")
        st.toggle("🖐️ Control por gestos (cámara)", key="usar_gestos")
        if ss.get("usar_gestos"):
            panel_gestos()
        st.button("🏠 Volver al inicio", on_click=al_inicio)


if ss.fase == "inicio":
    vista_inicio()
else:
    vista_tour()
