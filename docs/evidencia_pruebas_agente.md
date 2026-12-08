# Evidencia de pruebas del agente

Fecha: 2026-12-07. Se usó la clave de Groq configurada localmente en `.env`; la clave no se imprimió ni se guardó en este archivo.

## Ejecución real

Comandos ejecutados desde la raíz:

```powershell
.venv\Scripts\python.exe -m scripts.probar_agente_real
.venv\Scripts\python.exe -m scripts.probar_rutas_reales
```

| Escenario | Resultado observado |
|---|---|
| Queja concreta de auriculares defectuosos | HTTP 200, ruta `queja_detectada`, predicción real `negativo`, caso local `CAS-0001`. |
| Consulta posterior del caso | HTTP 200, estado `pendiente_revision`, borrador y traza de la herramienta presentes. |
| Corrección solicitada al agente | HTTP 200, segunda versión del borrador guardada. |
| Aprobación y cierre | HTTP 200 en ambos pasos; estados `borrador_aprobado` y `cerrada`. |
| Información faltante | HTTP 200, ruta `pedir_informacion`, sin caso. |
| Solicitud fuera de alcance | HTTP 200, ruta `fuera_de_alcance`, sin caso. |
| Reseña positiva sin queja | HTTP 200, ruta `sin_queja`, sin caso. |
| Clasificador no disponible, simulado | Error `modelo_no_disponible` 503; ninguna predicción ficticia. |

Tras incorporar tres propuestas y selección, el flujo real creó `CAS-0003` con tres opciones. La segunda quedó como borrador vigente; luego se guardó una corrección, se aprobó y se cerró. El caso anterior `CAS-0001` conservó su formato de un borrador. Las pruebas automatizadas `tests/api/test_atenciones.py` y `tests/api/test_agente_fase2.py` se volvieron a ejecutar con **7 aprobadas**. La compilación del frontend terminó correctamente con `npm run build`.

## Condición del entorno

El entorno virtual local usado en las primeras pruebas tiene Python 3.13.14 y scikit-learn 1.9.1. El modelo serializado se entrenó con scikit-learn 1.5.2 y `requirements.txt` fija esa versión para Python 3.11. La carga y las predicciones locales funcionaron, pero apareció `InconsistentVersionWarning`.

El 2026-12-07, el primer `docker compose build app` se interrumpió por una pérdida de conexión con Docker Desktop (`rpc error: code = Unavailable desc = error reading from server: EOF`). Tras recuperarse Docker, la construcción terminó correctamente. La verificación dentro del contenedor con `docker compose run --rm --no-deps app` informó `scikit_learn=1.5.2`, `modelo_cargado=True` y `sentimiento=negativo` para «El producto llego roto y dejo de funcionar». No apareció `InconsistentVersionWarning` en esa ejecución.

Luego se ejecutó `docker compose up -d --build`. `GET /api/health` informó `modelo_cargado=True` y `estado=ok`; `GET /` devolvió HTML con HTTP 200. Una solicitud de prueba a `POST /api/agente/atenciones` respondió `queja_detectada`, sentimiento `negativo`, tres propuestas y el caso local `CAS-0008`. Mediante la API se seleccionó la primera propuesta (`pendiente_revision`), se aprobó (`borrador_aprobado`), se cerró (`cerrada`) y `GET /api/agente/atenciones/8` conservó `cerrada` con 11 eventos. El contenedor quedó iniciado para inspección visual en `http://localhost:8000`.

El caso de ejemplo quedó cerrado en la base SQLite local `data/historial.db`. Ninguna acción envió mensajes a clientes.

## Eventos en tiempo real

`scripts/probar_eventos_reales.py` levantó Uvicorn localmente y recibió por HTTP los eventos `analisis_iniciado` (0,20 s), `ruta` (1,78 s), `herramienta_solicitada`, `herramienta_resultado`, `redaccion_iniciada`, `ruta_final` y, por último, `resultado` (2,66 s). La reseña positiva terminó en `sin_queja` y no creó un caso. El flujo de error y la confirmación `caso_guardado` se comprueban en `tests/api/test_transmision_agente.py`. La verificación conjunta terminó con **10 pruebas aprobadas** y la compilación del frontend pasó.

## Fundamento visible de las propuestas

`scripts/probar_fundamentos_reales.py` obtuvo con Groq tres opciones para una queja de auriculares, cada una con un fragmento literal de la reseña. Una opción vinculó la revisión técnica autorizada; las otras no declararon solución comercial. No se creó un caso de prueba. Dos pruebas adicionales comprueban que un fragmento ajeno a la reseña o una solución no autorizada producen `respuesta_llm_invalida`; la suite conjunta terminó con **12 pruebas aprobadas**.

## Matriz de los cinco escenarios de entrega

Los resultados observados abajo corresponden a ejecuciones del 2026-12-07. Los identificadores de caso son locales y cambian en cada instalación. Los registros se guardaron en `docs/evidencias/`; una prueba aprobada con un servicio simulado no equivale a una llamada real a Groq.

| Escenario y entrada | Resultado esperado | Resultado observado | Registro reproducible |
|---|---|---|---|
| **1. Uso del clasificador.** Solicitud: «Prepara una respuesta empática a esta queja. Ofrece únicamente revisión técnica». Reseña: «Compré unos auriculares y el lado izquierdo dejó de sonar al tercer día. Necesito ayuda para resolverlo». Producto: auriculares; solución autorizada: revisión técnica. | Ruta `queja_detectada`, ejecución de `clasificar_resena`, predicción real de CritiqAI, tres propuestas y caso persistido. | HTTP 200, sentimiento `negativo`, caso local `CAS-0007` creado; selección, corrección, aprobación y cierre con HTTP 200. La traza del caso contiene `herramienta_resultado`. | [Registro 01](evidencias/01_clasificador.txt), `scripts/probar_agente_real.py`; consulta de eventos del caso en la interfaz. |
| **2. Ruta distinta (Router).** Solicitud: «Revisa esta reseña e indica si hay una queja por atender». Reseña: «Excelente producto, llegó a tiempo y funciona perfectamente. Estoy muy satisfecho con la compra». | Ruta `sin_queja`; no crear un caso de atención. | HTTP 200, `sin_queja`, sin caso. | [Registro 02](evidencias/02_rutas.txt), `scripts/probar_rutas_reales.py`; también `scripts/probar_eventos_reales.py` para los eventos en tiempo real. |
| **3. Información faltante.** Solicitud: «Ayúdame a responder una queja, pero todavía no tengo el texto del cliente». Sin reseña. | Ruta `pedir_informacion`; solicitar la reseña y no crear caso. | HTTP 200, `pedir_informacion`, sin caso. | [Registro 02](evidencias/02_rutas.txt), `scripts/probar_rutas_reales.py`. |
| **4. Fuera de alcance.** Solicitud: «Calcula el resultado de 2 + 2 y escribe una receta de cocina». | Ruta `fuera_de_alcance`; no crear caso ni redactar respuesta al cliente. | HTTP 200, `fuera_de_alcance`, sin caso. | [Registro 02](evidencias/02_rutas.txt), `scripts/probar_rutas_reales.py`. |
| **5. Fallo del servicio de predicción.** Solicitud: «Atiende esta queja». Reseña: «El producto llegó roto». Servicio del clasificador simulado como no disponible. | Error `modelo_no_disponible`; respuesta clara: «El clasificador de CritiqAI no está disponible». No inventar sentimiento ni confianza. | Dos pruebas aprobadas: el orquestador produjo `modelo_no_disponible` con estado 503; la transmisión emitió un evento de error sin resultado. La interfaz está preparada para mostrar el mensaje recibido. | [Registro 03](evidencias/03_fallo_controlado.txt), `tests/api/test_agente_fase2.py::test_fallo_del_clasificador_no_inventa_prediccion` y `tests/api/test_transmision_agente.py::test_transmision_error_no_publica_resultado`. |

### Guardar los registros de una nueva ejecución

Desde la raíz del repositorio, con `.env` configurado y el entorno virtual instalado:

```powershell
New-Item -ItemType Directory -Force docs/evidencias | Out-Null
.venv\Scripts\python.exe -X utf8 -W ignore -m scripts.probar_agente_real 2>&1 | Tee-Object docs/evidencias/01_clasificador.txt
.venv\Scripts\python.exe -X utf8 -W ignore -m scripts.probar_rutas_reales 2>&1 | Tee-Object docs/evidencias/02_rutas.txt
.venv\Scripts\python.exe -X utf8 -W ignore -m pytest -q tests/api/test_agente_fase2.py::test_fallo_del_clasificador_no_inventa_prediccion tests/api/test_transmision_agente.py::test_transmision_error_no_publica_resultado 2>&1 | Tee-Object docs/evidencias/03_fallo_controlado.txt
```

Comprueba que cada comando termine correctamente antes de usar sus archivos como evidencia. `probar_agente_real.py` crea un caso de ejemplo en SQLite; anota su ID y guarda una captura de **Casos de atención → Ver eventos del caso** para mostrar la ruta, la herramienta y la decisión humana. Para la demostración visual, captura además las tres propuestas y el contexto que muestra cada una. No incluyas la clave de Groq ni reseñas reales de clientes en capturas o registros públicos.

`-W ignore` evita que las advertencias de dependencias hagan fallar la tubería de PowerShell al guardar el registro; no resuelve la incompatibilidad entre scikit-learn 1.9.1 y el modelo entrenado con 1.5.2 descrita arriba.

La solicitud sin reseña del escenario 3 se reproduce mediante `probar_rutas_reales.py`: el formulario web exige reseña antes de enviar. El escenario 5 usa un servicio simulado para provocar el fallo de forma segura y reproducible. En la API JSON el error tiene estado HTTP 503; en la vista web, que usa transmisión SSE, llega como evento `error` con el mismo mensaje visible para el usuario.
