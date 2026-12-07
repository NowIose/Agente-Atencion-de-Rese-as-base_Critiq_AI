# Plan inicial: agente de atención de quejas

## Contexto

El proyecto del primer parcial, **CritiqAI**, es una aplicación web que clasifica reseñas de productos en español como positivas o negativas. Utiliza un pipeline de NLP con TF-IDF y regresión logística, expuesto mediante una API. El parcial final pide desarrollar individualmente un agente integrado en esa aplicación, usar el resultado real del servicio de predicción y aplicar al menos dos patrones agénticos.

## Caso de uso acordado

**Tarea:** ayudar a un vendedor a atender una queja expresada en una reseña de producto. El agente identifica el problema descrito, consulta el clasificador de CritiqAI, registra un caso de atención y propone un siguiente paso y un borrador de respuesta al cliente. La respuesta queda sujeta a revisión humana.

**Entrada mínima:** texto de la reseña. Cuando sea indispensable para dar una recomendación concreta, el agente solicita el producto afectado o las soluciones que el vendedor puede ofrecer. El nombre del cliente, el número de pedido y el tono deseado son datos opcionales.

**Resultado verificable:**

1. Sentimiento devuelto por el clasificador existente.
2. Problema identificado a partir del texto de la reseña.
3. Acción de atención sugerida, sin inventar políticas, datos del pedido ni compensaciones.
4. Caso de atención guardado con identificador y estado abierto o cerrado.
5. Borrador de respuesta al cliente y su estado de revisión: pendiente, aprobado o devuelto para corrección.
6. Registro de la ruta elegida, las herramientas utilizadas, sus resultados, las decisiones del vendedor y los errores.

Aprobar un borrador no cierra el caso ni envía la respuesta. El vendedor marca la atención como cerrada cuando corresponda. El flujo y las reglas están desarrollados en [el modelamiento funcional](docs/modelamiento_agente_atencion_quejas.md).

La arquitectura acordada extiende el frontend y backend actuales: nueva vista en `frontend/`, endpoints separados en `api/agente/` y herramientas del LLM en `agente/herramientas/`. El modelo entrenado se reutiliza. El registro persistente en `db/` se incorporará después de la integración inicial; forma parte de la funcionalidad final. Véase el [diseño técnico](docs/diseno_tecnico_agente_atencion_quejas.md).

El [plan de construcción](docs/plan_construccion_agente_atencion_quejas.md) contiene las fases, criterios de finalización y el estado actual del trabajo.

Una reseña negativa no implica necesariamente una queja concreta. El agente debe distinguir entre una opinión negativa general y un problema atendible.

## Patrones elegidos

| Patrón | Intervención en el caso |
|---|---|
| **Router** | El LLM decide durante la ejecución si puede atender la solicitud, necesita más información o debe indicar que está fuera del alcance. |
| **Tool use** | El agente llama al servicio real de predicción de CritiqAI y utiliza su clasificación en el flujo principal. |
| **Human in the loop** | El vendedor aprueba el borrador o solicita una corrección antes de marcar la respuesta como final. |

El LLM toma decisiones durante la ejecución; el clasificador de CritiqAI aporta la predicción de sentimiento. Son funciones distintas.

## Plan a seguir

1. **Precisar el alcance:** definir qué solicitudes atenderá el agente, qué datos son indispensables y qué acciones puede sugerir sin asumir políticas comerciales inexistentes.
2. **Definir el flujo de conversación:** especificar las rutas del Router, la consulta al clasificador, el tratamiento de resultados y errores, y el punto de aprobación humana.
3. **Preparar el proyecto individual:** identificar la versión base de CritiqAI y crear un repositorio independiente que conserve el historial de autoría. Mantener el trabajo grupal como referencia.
4. **Integrar el agente en la aplicación web:** añadir la interacción con el LLM y el acceso al servicio de predicción existente, con validación de entradas, límites de llamadas y registro de ejecución.
5. **Preparar las evidencias:** documentar al menos cinco casos reproducibles: uso correcto del clasificador, otra ruta, información incompleta, solicitud fuera de alcance y fallo del servicio de predicción. Registrar entrada, resultado esperado, resultado observado y ejecución.
6. **Preparar la entrega:** redactar un informe técnico breve con diagrama del flujo, justificación de patrones y matriz de casos; incluir instrucciones de instalación, configuración y ejecución, declaración de uso de asistentes de IA y una demostración que quepa en dos minutos.

## Decisiones pendientes

- Nombre definitivo del agente y del repositorio individual.
- Alcance exacto de las acciones comerciales que el vendedor podrá autorizar.
- Confirmar en la defensa el modelo de Groq configurado; el predeterminado es `openai/gpt-oss-120b`.

Este documento registra la planificación acordada hasta ahora; todavía no define la implementación técnica.
