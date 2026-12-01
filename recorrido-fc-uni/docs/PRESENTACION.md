# Guía de presentación y entrega

**Fecha:** viernes 4 de diciembre, 12:00 – 3:00 pm.

## Entregables (marcar al terminar)
- [ ] Repositorio en GitHub (enlace en el README)
- [ ] App desplegada (enlace en el README)
- [ ] Video demo de la ejecución (enlace en el README)
- [ ] Presentación lista

## Cronograma restante
| Día | Qué |
|---|---|
| Mar 1 | Grabar (ver `indicaciones_para_grabar.md`). Subir el repo a GitHub con los videos de relleno |
| Mié 2 | Terminar tomas → `procesar_videos.py` → reemplazar videos. Completar textos de `data/estaciones.json` |
| Jue 3 | Calibrar gestos (`probar_gestos.py`). Desplegar. **Grabar el video demo.** Ensayar. Congelar cambios a las 8 pm |
| Vie 4 | Probar todo 1 h antes. Presentar |

## Guion (~10 min)
1. **Qué es y para qué** (1 min): recorrido virtual de la Facultad de Ciencias controlado con gestos.
2. **Demo en vivo** (3–4 min): comenzar, ir a una estación con dedos, pausar con el puño, mostrar el mapa y la ficha.
3. **Visión por computador** (3 min): MediaPipe Hands, conteo de dedos por distancias, confirmación temporal,
   estabilización de video con flujo óptico (mostrar un clip antes/después).
4. **Arquitectura y despliegue** (1 min): Streamlit + streamlit-webrtc, por qué no `VideoCapture(0)`.
5. **Retos** (1 min): compatibilidad de versiones (MediaPipe sin `solutions`, Starlette), gestos accidentales, cámara desplegada.

## Video demo (sugerencia, 2–3 min)
Grabación de pantalla con la cámara visible: pantalla de inicio → comenzar → gesto 3 → gesto 5 → puño (pausa) →
puño (reanuda) → botones. Subir a YouTube (no listado) o Drive y pegar el enlace en el README.

## Checklist de la demo
- [ ] Laptop con `streamlit run app.py` ya corriendo y probada con la cámara
- [ ] Permiso de cámara concedido en el navegador; Chrome o Edge
- [ ] Mano a 40–60 cm de la cámara, fondo sin otras manos/caras cerca, buena luz de frente
- [ ] Volumen no necesario (los videos no tienen audio)
- [ ] Plan B: botones (siempre funcionan), el enlace desplegado, el video demo grabado
- [ ] Llegar 30 min antes: proyector, cable/adaptador, red
