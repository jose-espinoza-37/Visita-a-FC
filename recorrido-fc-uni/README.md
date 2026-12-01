# 🔬 Recorrido virtual · Facultad de Ciencias (UNI)

Recorrido en video por cinco lugares de la Facultad de Ciencias de la UNI, **controlado con gestos de la mano**
mediante la cámara web. Hecho con **Python + Streamlit + MediaPipe Hands + OpenCV**.

> Proyecto académico — tarea: *recorrido de la facultad de ciencias*.
> Enlaces de entrega: **Repositorio:** _(este)_ · **App desplegada:** _(pegar enlace)_ · **Video demo:** _(pegar enlace)_

## Cómo funciona

El visitante recorre 5 estaciones. En cada una se reproduce el **tramo** caminando hasta ella y luego una
**panorámica** en bucle, junto con una ficha informativa. Se puede navegar con botones o con la mano:

| Gesto | Acción |
|---|---|
| ☝️ ✌️ 🤟 🖖 🖐️ (1 a 5 dedos) | Ir a la estación 1 a 5 |
| ✊ Puño | Pausar / reanudar |

El gesto debe mantenerse ~0,8 s (barra verde de confirmación) y hay 2 s de espera entre acciones,
para evitar activaciones accidentales. Sin cámara, todo funciona con los botones.

## Ejecutar en local

Requiere **Python 3.12** y **ffmpeg** (solo para las herramientas de video).

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Abre http://localhost:8501. El repo ya incluye videos de **relleno** para probar todo desde el primer minuto.

> ⚠️ La cámara del navegador solo funciona en `https://` o en `http://localhost`. Si abres la app desde otro
> dispositivo con `http://192.168.x.x:8501`, el navegador bloqueará la cámara.

## Reemplazar los videos de relleno por las grabaciones reales

1. Graba siguiendo [`docs/indicaciones_para_grabar.md`](docs/indicaciones_para_grabar.md).
2. Copia las **mejores tomas** a una carpeta `videos_originales/` (no se sube a git), nombradas por código:
   `R0…R4` (tramos) y `P1…P5` (panorámicas), p. ej. `R2_toma2.mp4`, `P4.mp4`.
   Si hay varias tomas del mismo código, deja una o agrega `_mejor` al nombre de la elegida.
3. Procésalas (estabiliza con OpenCV y comprime para web con ffmpeg):
   ```bash
   python tools/procesar_videos.py --carpeta videos_originales
   ```
   Escribe en `static/video/` con los nombres que pide `data/estaciones.json`.
   Un solo archivo: `python tools/procesar_videos.py entrada.mp4 salida.mp4` (opciones: `--radio`, `--zoom`, `--crf`).
4. Edita los textos reales en [`data/estaciones.json`](data/estaciones.json) (nombre, descripción, datos, integrantes).
   Los textos de las estaciones 2, 3 y 5 son **provisionales**.
5. Recarga la app. Si falta algún video, la app avisa cuál.

| Código | Video | Archivo en `static/video/` |
|---|---|---|
| R0 / P1 | Acceso → Fachada | `r0_acceso_fachada.mp4` / `p1_fachada.mp4` |
| R1 / P2 | Fachada → Hall | `r1_fachada_hall.mp4` / `p2_hall.mp4` |
| R2 / P3 | Hall → Aulas | `r2_hall_aulas.mp4` / `p3_aulas.mp4` |
| R3 / P4 | Aulas → Laboratorios | `r3_aulas_laboratorios.mp4` / `p4_laboratorios.mp4` |
| R4 / P5 | Laboratorios → Biblioteca | `r4_laboratorios_biblioteca.mp4` / `p5_biblioteca.mp4` |

## Calibrar los gestos con tu cámara

```bash
python tools/probar_gestos.py
```
Abre una ventana con la cámara, los puntos de la mano y qué dedos detecta (`P I M A M`, mayúscula = levantado).
Si algún dedo se cuenta mal (sobre todo el pulgar), ajusta `FACTOR_DEDO` o `RATIO_PULGAR` en
[`recorrido/gestos.py`](recorrido/gestos.py). Conviene hacerlo antes de la presentación, con la luz del salón.

## Técnicas de visión por computador usadas

- **Detección de manos (MediaPipe Hands)**: 21 puntos de la mano por cuadro, modelo ligero (`model_complexity=0`).
- **Conteo de dedos** (evolución de la Semana 14): compara distancias a la muñeca, por lo que no depende de la
  orientación de la mano ni de si es derecha o izquierda (el pulgar se decide con distancias, no con la coordenada x).
- **Confirmación temporal de gestos**: un gesto solo cuenta si se mantiene un tiempo, con periodo de espera y
  "liberación" (un puño sostenido no alterna pausa/reanudar sin parar).
- **Estabilización de video (OpenCV)**: puntos con `goodFeaturesToTrack`, flujo óptico Lucas-Kanade,
  movimiento de cámara con `estimateAffinePartial2D`, trayectoria suavizada con promedio móvil y corrección por
  cuadro con `warpAffine` + zoom para ocultar bordes. En una prueba sintética la sacudida cuadro a cuadro bajó de
  13,9 px a 1,5 px.

## Arquitectura

```
app.py                      Interfaz Streamlit (vistas inicio / recorrido, navegación, gestos)
recorrido/
  gestos.py                 Conteo de dedos y confirmación de gestos (lógica pura, probada)
  vision.py                 DetectorGestos: MediaPipe + dibujo del HUD sobre cada cuadro
  camara.py                 streamlit-webrtc: la cámara es la del visitante (navegador)
  reproductor.py + frontend/ Componente de video (HTML puro): encadena tramo→panorámica y pausa sin reiniciar
  estaciones.py, ui.py      Carga de datos y piezas visuales
data/estaciones.json        Contenido editable de cada estación
static/                     Videos e imágenes, servidos en /app/static (enableStaticServing)
tools/                      generar_placeholders, procesar_videos, probar_gestos
tests/                      pytest
```

**Por qué `streamlit-webrtc` y no `cv2.VideoCapture(0)`**: `VideoCapture(0)` abre la cámara del *servidor*, así que
en una app desplegada no ve al visitante. Con WebRTC el navegador envía los cuadros y se procesan en Python.
La imagen **no se guarda**: solo se usa para detectar la mano.

Los gestos confirmados pasan del hilo de la cámara a la interfaz mediante una cola que un `st.fragment`
(`run_every=0.4`) consulta y, al haber un evento, ejecuta `st.rerun()`.

## Pruebas

```bash
pip install -r requirements-dev.txt
pytest
```
79 pruebas: conteo de dedos con manos sintéticas (6 formas × 5 giros × espejo), confirmador de gestos con reloj
simulado, estabilizador (recupera el temblor inyectado), modo por lotes, datos del tour y la app completa con `AppTest`.

Además se verificó manualmente en un navegador real (Chromium headless con webcam falsa): navegación, encadenado
tramo→panorámica, pausa que conserva la posición, conexión WebRTC y gesto simulado → cambio de estación y pausa.
**Lo único no verificado con manos reales es la precisión del conteo de dedos**: calibrar con `tools/probar_gestos.py`.

## Despliegue (Streamlit Community Cloud)

1. Sube el repo a GitHub (sin `videos_originales/`; los videos comprimidos de `static/video/` sí).
2. En https://share.streamlit.io → *New app* → elige repo, rama y `app.py`.
3. En **Advanced settings** elige **Python 3.12** (MediaPipe 0.10.14 no tiene ruedas para 3.13+).
4. Despliega. `requirements.txt` y `packages.txt` se instalan solos.

**Cámara desplegada:** WebRTC suele conectar con el STUN de Google, pero en redes restrictivas (universidad, datos
móviles) puede necesitar un servidor **TURN**. Si en la app desplegada la cámara se queda en "Iniciando…", agrega uno
en *Secrets* con el formato de [`.streamlit/secrets.toml.example`](.streamlit/secrets.toml.example) (p. ej. el plan
gratuito de Metered u otro proveedor).

> **Recomendación para la presentación:** correr la app **en local** (`streamlit run app.py` en la laptop que
> proyecta) y dejar el enlace desplegado como entrega. Así la cámara no depende de la red del salón.

## Problemas frecuentes

| Síntoma | Causa / solución |
|---|---|
| Videos no cargan (error 500 en `/app/static/…`) | `starlette` ≥ 1.0 es incompatible con Streamlit 1.60: usa las versiones de `requirements.txt` |
| `module 'mediapipe' has no attribute 'solutions'` | MediaPipe reciente eliminó esa API: usa `mediapipe==0.10.14` |
| `ImportError: libGL.so.1` en el servidor | Falta `packages.txt` (`libgl1`, `libglib2.0-0`) |
| La cámara no pide permiso | El sitio no es `https` ni `localhost` |
| La cámara se queda en "Iniciando…" al desplegar | Falta servidor TURN (ver Despliegue) |
| El video no avanza al abrir la página | El navegador bloqueó el autoplay: pulsa **Repetir** |

## Créditos

Foto de portada: material del curso (UNI). Datos de la Facultad: sitio oficial de la Facultad de Ciencias, UNI
(https://fc.uni.edu.pe). Integrantes: _(completar en `data/estaciones.json`)_.
