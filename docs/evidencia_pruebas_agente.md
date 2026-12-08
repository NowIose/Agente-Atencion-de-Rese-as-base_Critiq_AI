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

El entorno virtual local usado en estas pruebas tiene Python 3.13.14 y scikit-learn 1.9.1. El modelo serializado se entrenó con scikit-learn 1.5.2 y `requirements.txt` fija esa versión para Python 3.11. La carga y las predicciones funcionaron, pero apareció `InconsistentVersionWarning`; para la entrega debe verificarse la ejecución en un entorno que respete las versiones fijadas. No se probó todavía `docker compose up --build`.

El caso de ejemplo quedó cerrado en la base SQLite local `data/historial.db`. Ninguna acción envió mensajes a clientes.

## Eventos en tiempo real

`scripts/probar_eventos_reales.py` levantó Uvicorn localmente y recibió por HTTP los eventos `analisis_iniciado` (0,20 s), `ruta` (1,78 s), `herramienta_solicitada`, `herramienta_resultado`, `redaccion_iniciada`, `ruta_final` y, por último, `resultado` (2,66 s). La reseña positiva terminó en `sin_queja` y no creó un caso. El flujo de error y la confirmación `caso_guardado` se comprueban en `tests/api/test_transmision_agente.py`. La verificación conjunta terminó con **10 pruebas aprobadas** y la compilación del frontend pasó.

## Fundamento visible de las propuestas

`scripts/probar_fundamentos_reales.py` obtuvo con Groq tres opciones para una queja de auriculares, cada una con un fragmento literal de la reseña. Una opción vinculó la revisión técnica autorizada; las otras no declararon solución comercial. No se creó un caso de prueba. Dos pruebas adicionales comprueban que un fragmento ajeno a la reseña o una solución no autorizada producen `respuesta_llm_invalida`; la suite conjunta terminó con **12 pruebas aprobadas**.
