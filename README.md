# Agente de atención de quejas basado en CritiqAI

Proyecto individual que amplía [CritiqAI, el proyecto grupal original](https://github.com/NowIose/Proyecto-Topicos-modelo-de-lenguaje-que-clasificador-de-emociones), una aplicación web de clasificación de reseñas desarrollada para el primer parcial. El código y el modelo entrenado de CritiqAI están incluidos en este repositorio. El agente los utiliza como base: cuando recibe una reseña de producto, puede llamar a `clasificar_resena` para obtener el sentimiento y la confianza calculados por el pipeline original de TF-IDF y Regresión Logística. **No necesita reentrenar el modelo** para funcionar.

El agente atiende quejas de productos en español. Usa un LLM de Groq para decidir la ruta de atención (**Router**), consultar el clasificador de CritiqAI cuando corresponde (**Tool use**) y preparar tres respuestas posibles. El vendedor elige una, puede pedir correcciones, aprobarla y cerrar el caso (**Human in the loop**). Los casos, borradores y eventos se guardan en SQLite. La aplicación no envía mensajes al cliente ni realiza reembolsos o cambios automáticamente.

CritiqAI y el agente comparten la aplicación y el backend, pero tienen vistas y código propios:

| Parte | Ubicación |
|---|---|
| Clasificador original de CritiqAI | `src/`, `artifacts/`, `api/servicio.py` |
| Interfaz del agente y lista de casos | `frontend/src/agente/` |
| Rutas HTTP del agente | `api/agente/` |
| Orquestador y herramienta | `agente/` |
| Persistencia de casos y eventos | `db/atenciones.py` |

## Puesta en marcha recomendada: Docker

Necesitas Docker Desktop en ejecución y una clave API de [Groq](https://console.groq.com/keys). Desde la raíz del repositorio:

```powershell
Copy-Item .env.example .env
```

Abre `.env` y reemplaza `PEGA_AQUI_TU_CLAVE` por tu clave. El modelo LLM predeterminado se indica en `GROQ_MODEL`; la misma clave sirve para los modelos disponibles en tu cuenta. `.env` está excluido de Git y no se copia a la imagen.

```powershell
docker compose up -d --build
docker compose ps
```

Abre **http://localhost:8000**. Desde la cabecera de CritiqAI entra a **Agente de atención de quejas**; también puedes abrir `http://localhost:8000/?vista=agente`. La lista de casos está en `http://localhost:8000/?vista=casos`. La API se documenta en `http://localhost:8000/docs` y su estado se consulta en `http://localhost:8000/api/health`.

Docker usa Python 3.11 y scikit-learn 1.5.2, la versión con la que se entrenó el modelo. El directorio local `data/` se monta en el contenedor para conservar los casos de SQLite entre reinicios. Para detener la aplicación:

```powershell
docker compose down
```

## Ejecución local sin Docker

Usa **Python 3.11** y **Node.js 18 o superior**. El `.venv` usado con Python 3.13 y scikit-learn 1.9.1 puede cargar el modelo con una advertencia de incompatibilidad; para reproducir el entorno de entrenamiento usa Python 3.11 y las versiones de `requirements.txt`.

```powershell
python --version  # confirma Python 3.11
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env  # si todavía no existe
```

Configura la clave en `.env`, compila el frontend y levanta el backend:

```powershell
cd frontend
npm ci
npm run build
cd ..
uvicorn api.main:app --port 8000
```

El repositorio ya contiene el modelo entrenado en `artifacts/`. El agente requiere la clave de Groq; la clasificación original de CritiqAI puede arrancar sin ella.

## Evidencias y documentación

- [Informe final del agente](docs/informe_final_agente.md): caso de uso, arquitectura, patrones y resultados.
- [Matriz de cinco pruebas](docs/evidencia_pruebas_agente.md): entradas, resultados esperados, observados y registros.
- [Registros de ejecución](docs/evidencias/): salida de las pruebas reproducibles.

Los documentos de planificación y el enunciado del parcial se conservan solo en el equipo de desarrollo; no forman parte de la entrega publicada.
