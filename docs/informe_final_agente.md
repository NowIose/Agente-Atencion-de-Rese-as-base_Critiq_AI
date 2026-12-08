# Informe breve: agente de atención de quejas

**Autor:** completar con el nombre del estudiante.

**Proyecto base:** CritiqAI, clasificador de sentimiento de reseñas de productos en español.

**Implementación individual:** agente de atención de quejas sobre el proyecto base.

## 1. Caso de uso y resultado verificable

El vendedor introduce una solicitud y una reseña. Puede indicar el producto, su tipo y las soluciones que está autorizado a ofrecer. El agente decide si puede atender la solicitud, consulta el clasificador de CritiqAI cuando corresponde y, si identifica una queja concreta, registra un caso con tres propuestas de respuesta. El vendedor elige una, puede pedir una corrección, aprobarla y cerrar el caso. Las decisiones y eventos quedan disponibles para consulta.

Una atención válida se verifica mediante el identificador del caso, la predicción real de CritiqAI, las tres propuestas, el estado guardado y la traza de ejecución. El sistema prepara respuestas para uso manual: no envía mensajes al cliente ni ejecuta cambios, cobros o reembolsos.

## 2. Arquitectura y flujo

```mermaid
flowchart TD
    A["Vendedor: solicitud, reseña y soluciones autorizadas"]
    B["Vista React del agente"]
    C["API FastAPI: validar entrada y límites"]
    D{"Router con Groq: ¿qué ruta corresponde?"}

    A --> B --> C --> D
    D -->|Faltan datos| E["Pedir información concreta"]
    D -->|Fuera de alcance| F["Explicar el alcance del agente"]
    D -->|Reseña atendible| G["Tool use: solicitar clasificar_resena"]

    G --> H["Backend: validar herramienta y argumentos"]
    H --> I["CritiqAI: ejecutar el modelo entrenado"]
    I -->|Fallo de predicción| J["Informar el error sin inventar sentimiento"]
    I -->|Predicción real| K["Devolver sentimiento y confianza a Groq"]
    K --> L{"Groq: ¿hay una queja concreta?"}

    L -->|No| M["Ruta sin_queja: explicar el resultado"]
    L -->|Falta contexto| E
    L -->|Sí| N["Preparar acción y tres propuestas"]
    N --> O["Validar evidencia citada y solución autorizada"]
    O --> P["SQLite: guardar caso, propuestas y eventos"]
    P --> Q["Vista React: mostrar alternativas y pasos"]
    Q --> R{"Human in the loop: vendedor elige una"}
    R --> S["Borrador pendiente de revisión"]

    S -->|Pedir corrección| T["Groq redacta nueva versión"]
    T --> U["SQLite conserva las versiones"]
    U --> S
    S -->|Aprobar| V["Borrador aprobado para uso manual"]
    V --> Y{"Vendedor: ¿concluyó la atención?"}
    Y -->|No| Z["Mantener caso abierto y aprobado"]
    Y -->|Sí| W["Cerrar caso y registrar decisión"]

    E --> X["Registrar ruta sin crear caso"]
    F --> X
    J --> X
    M --> X

    classDef router fill:#D3E3FD,stroke:#0B57D0,color:#041E49;
    classDef tool fill:#FEF7E0,stroke:#B57B00,color:#5F4300;
    classDef human fill:#E6F4EA,stroke:#146C2E,color:#0D4A1F;
    classDef alternate fill:#F0F4F9,stroke:#747775,color:#1F1F1F;
    class D,L router;
    class G,H,I,K tool;
    class R,S,T,U,V,W,Y,Z human;
    class E,F,J,M,X alternate;
```

Las vistas están en `frontend/src/agente/`, las rutas en `api/agente/`, el orquestador y la herramienta en `agente/`, y la persistencia en `db/atenciones.py`. La clave de Groq permanece en el backend. El modelo de sentimiento original se reutiliza sin reentrenarlo.

## 3. Patrones aplicados

| Patrón | Aplicación concreta | Efecto observable |
|---|---|---|
| **Router** | Groq decide entre pedir información, indicar que la solicitud está fuera de alcance o solicitar la clasificación. Después de la predicción determina si la reseña contiene una queja concreta. | La reseña positiva de la prueba toma la ruta `sin_queja` y no crea un caso. |
| **Tool use** | Groq puede solicitar `clasificar_resena`. El backend valida la llamada y ejecuta una sola consulta al servicio de predicción existente de CritiqAI. | El caso de prueba registra `herramienta_solicitada` y `herramienta_resultado`, con sentimiento y confianza reales. |
| **Human in the loop** | El vendedor selecciona una propuesta y decide si pide corrección, aprueba el borrador o cierra la atención. | Los estados y las versiones del borrador quedan persistidos; ninguna propuesta se envía automáticamente. |

El sentimiento orienta el análisis, pero no demuestra por sí mismo que exista una queja. Las propuestas citan un fragmento literal de la reseña y solo pueden vincular una solución comercial indicada por el vendedor. El vendedor revisa el texto final antes de usarlo.

## 4. Pruebas y evidencias

La [matriz detallada](evidencia_pruebas_agente.md#matriz-de-los-cinco-escenarios-de-entrega) incluye entrada, resultado esperado, resultado observado y registro de ejecución para cada escenario. Resumen:

| Caso exigido | Resultado observado | Registro |
|---|---|---|
| Solicitud válida que usa el modelo del primer parcial | `queja_detectada`, sentimiento negativo, tres propuestas y caso persistido. | [01: clasificador](evidencias/01_clasificador.txt) |
| Solicitud válida con otra ruta | `sin_queja`, sin crear caso. | [02: rutas](evidencias/02_rutas.txt) |
| Solicitud incompleta | `pedir_informacion`, sin crear caso. | [02: rutas](evidencias/02_rutas.txt) |
| Solicitud fuera del alcance | `fuera_de_alcance`, sin crear caso. | [02: rutas](evidencias/02_rutas.txt) |
| Fallo del servicio de predicción | Error `modelo_no_disponible` y mensaje claro; prueba controlada, sin predicción inventada. | [03: fallo controlado](evidencias/03_fallo_controlado.txt) |

El fallo se simula en pruebas automatizadas para reproducirlo sin alterar el modelo entrenado. La ruta de error de la API JSON usa HTTP 503; la vista recibe un evento de error por SSE y muestra el mensaje. Las otras cuatro rutas se probaron con Groq real. La compilación del frontend y las pruebas automatizadas del agente también pasaron.

## 5. Ejecución y comprobación de despliegue

En una instalación nueva, copiar `.env.example` a `.env`, introducir una clave propia de Groq y ejecutar `docker compose up -d --build` desde la raíz. La aplicación queda en `http://localhost:8000`; `GET /api/health` permite comprobar que el clasificador cargó. El [README](../README.md#instalación-desde-cero) contiene la instalación local y las otras opciones de arranque.

La imagen usa Python 3.11 y scikit-learn 1.5.2, la versión con la que se entrenó el modelo. En Docker se comprobó carga y predicción sin advertencia de incompatibilidad. También se probó por HTTP la aplicación completa: API y frontend respondieron, y el caso local `CAS-0008` pasó por creación, selección, aprobación y cierre; al consultarlo conservó el estado `cerrada` y 11 eventos. El `.venv` local usa scikit-learn 1.9.1 y mantiene la advertencia de versión, por lo que la evidencia de compatibilidad corresponde al contenedor.

## 6. Alcance y uso de asistentes de IA

El agente está limitado a reseñas de productos en español y a la preparación de atención para el vendedor. No consulta datos reales de pedidos ni envía respuestas. Una revisión humana sigue siendo necesaria antes de utilizar el borrador.

Se utilizó **Codex** como apoyo para análisis, diseño, implementación, depuración, pruebas y redacción de documentación. El agente desarrollado utiliza **Groq** como proveedor del LLM durante su funcionamiento y **CritiqAI** como herramienta de clasificación. El estudiante debe revisar esta declaración y añadir cualquier otra herramienta de IA que haya usado antes de entregar el informe.
