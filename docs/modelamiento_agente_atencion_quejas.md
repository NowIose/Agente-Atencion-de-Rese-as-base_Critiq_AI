# Modelamiento funcional: agente de atención de quejas

## 1. Caso de uso

**Actor principal:** vendedor o responsable de atención al cliente.

**Objetivo:** convertir una reseña que expresa una queja sobre un producto en un caso de atención registrado, con una acción propuesta y un borrador de respuesta que el vendedor pueda revisar.

**Inicio:** el vendedor entrega el texto de la reseña y solicita ayuda para atenderla.

**Fin satisfactorio:** la aplicación registra un caso identificable y el vendedor recibe el sentimiento calculado por CritiqAI, una descripción del problema, una acción sugerida y tres propuestas de respuesta. El vendedor elige una, la aprueba o pide una corrección. Posteriormente puede marcar la atención como cerrada. Aprobar el borrador no envía un mensaje ni cierra el caso.

**Alcance:** reseñas de productos en español. El agente puede sugerir verificaciones, preguntas al cliente y respuestas prudentes. No consulta pedidos, concede reembolsos, promete cambios ni envía mensajes porque esas capacidades y políticas no forman parte del proyecto base.

## 2. Información de entrada y salida

| Información | Necesidad | Uso |
|---|---|---|
| Texto de la reseña | Obligatorio | Determinar si hay una queja y consultar el clasificador. |
| Nombre o descripción del producto | Opcional | Personalizar la respuesta si está disponible. |
| Tipo de producto | Opcional | Adaptar las tres propuestas al contexto sin inventar características del producto. |
| Soluciones autorizadas por el vendedor | Opcional | Sugerir una opción comercial concreta solo cuando se haya proporcionado. |
| Nombre del cliente, pedido y tono | Opcionales | Personalizar la redacción; no se infieren. |
| Comentario del vendedor sobre el borrador | Condicional | Corregir el borrador durante la revisión humana. |

**Salida de una queja atendible:** identificador del caso, sentimiento y confianza devueltos por CritiqAI, problema identificado con evidencia en la reseña, siguiente paso sugerido, tres respuestas alternativas, opción elegida, estado de revisión y registro de ejecución. Los términos clave del clasificador pueden mostrarse como apoyo, pero no prueban por sí solos la causa de la queja.

Si faltan datos necesarios para una propuesta concreta, la salida es una pregunta específica. Si la solicitud queda fuera del alcance, la salida explica el límite. Si falla el clasificador, la salida informa del fallo sin presentar una clasificación inventada.

## 3. Flujo principal y patrones

```mermaid
flowchart TD
    A[Vendedor envía solicitud y reseña] --> B[Validar entrada y límites]
    B --> C{LLM Router: ¿qué corresponde hacer?}
    C -->|Falta reseña o dato indispensable| D[Pedir información concreta]
    C -->|Fuera del alcance| E[Explicar el límite]
    C -->|Reseña atendible| F[Tool use: consultar CritiqAI]
    F -->|Error| G[Informar fallo y registrarlo]
    F -->|Predicción real| H{LLM: ¿hay una queja concreta?}
    H -->|No| I[Explicar el análisis sin proponer atención de queja]
    H -->|Sí, faltan datos para una acción concreta| D
    H -->|Sí| J[Proponer acción y tres respuestas]
    J --> N[Registrar caso de atención abierto]
    N --> S[Vendedor elige una respuesta]
    S --> K{Human in the loop: revisión del vendedor}
    K -->|Aprueba| L[Marcar borrador como aprobado]
    K -->|Pide corrección| M[Revisar borrador según comentario]
    M --> K
    L --> O{Vendedor: ¿atención concluida?}
    O -->|Sí| P[Cerrar caso]
    O -->|No| Q[Mantener caso abierto]
```

El **Router** usa el LLM para elegir una ruta durante la ejecución. **Tool use** consulta el servicio de predicción original y usa su resultado real. **Human in the loop** exige una decisión explícita del vendedor antes de aprobar la respuesta. El LLM también decide después de la predicción si la reseña describe un problema atendible; el sentimiento no equivale automáticamente a una queja.

## 4. Reglas de decisión

| Situación | Ruta | Resultado esperado |
|---|---|---|
| No hay reseña o el texto no permite identificar el problema | Pedir información | Una pregunta concreta; sin borrador especulativo. |
| Solicitud ajena a reseñas de productos | Fuera de alcance | Explicación breve del alcance. |
| Reseña válida con queja concreta | Consultar modelo y registrar atención | Caso abierto con predicción real, problema, acción y tres respuestas pendientes de selección. |
| El vendedor elige una respuesta | Selección humana | La opción se convierte en borrador vigente pendiente de revisión. |
| Reseña válida sin queja concreta | Consultar modelo y explicar | Predicción real y explicación; no se inventa una reclamación. |
| El modelo no está disponible o falla | Error de herramienta | Aviso claro y registro del error; sin sentimiento supuesto. |
| El vendedor aprueba | Aprobación humana | Borrador aprobado; caso aún abierto. |
| El vendedor pide cambios | Corrección humana | Nuevo borrador que incorpore la indicación y vuelva a revisión. |
| El vendedor confirma que terminó la atención | Cierre | Caso marcado como cerrado, con fecha y decisión registradas. |

La predicción **negativa** orienta la atención, pero el LLM debe apoyarse en el texto para describir el problema. Una predicción **positiva** tampoco impide reconocer una queja expresada en una reseña mixta. Si ambos indicios discrepan, el agente debe mostrar el resultado real y expresar la incertidumbre de su interpretación.

## 5. Registro, estados y evidencia

Se crea un **caso de atención** cuando el agente identifica una queja concreta y dispone de una predicción real. El caso conserva un identificador, fecha, reseña, resultado del clasificador, problema identificado, acción sugerida, borrador vigente y decisiones del vendedor. Una solicitud incompleta, fuera del alcance o con fallo de predicción queda en el registro de ejecución, pero no crea un caso de atención normal. Si falla el guardado del caso, la aplicación debe informar que la atención no quedó registrada.

El caso comienza en `pendiente_seleccion`. Al elegir una propuesta pasa a `pendiente_revision`; después puede quedar con `correccion_solicitada`, `borrador_aprobado` o `cerrada`. Aprobar un texto no demuestra que se haya atendido al cliente. El vendedor decide cuándo cerrar el caso. La aplicación permite consultar los casos y sus cambios de estado.

Cada ejecución debe registrar la ruta seleccionada, la llamada al clasificador, su resultado o error, las decisiones del LLM y la decisión del vendedor. El registro debe permitir reconstruir una demostración sin guardar credenciales. El historial de predicciones que ya existe en CritiqAI no sustituye el registro de casos; ambos representan información diferente.

La implementación debe reutilizar la validación actual de reseñas de CritiqAI (máximo de 5000 caracteres) y acotar las llamadas al LLM y a las herramientas por solicitud. Los límites exactos de llamadas y el tiempo de espera se fijarán al diseñar la implementación.

## 6. Casos previstos para la evidencia del parcial

1. Queja válida que consulta el modelo, registra un caso abierto y produce un borrador pendiente de aprobación.
2. Reseña válida sin queja concreta que toma una ruta distinta después de la predicción.
3. Solicitud incompleta que produce una pregunta específica.
4. Solicitud fuera del alcance que no intenta ejecutar herramientas de predicción.
5. Fallo del clasificador que produce una respuesta clara y deja registro del error.

Para cada caso se documentarán entrada, resultado esperado, resultado observado y registro de ejecución. La aprobación, corrección y cierre del caso pueden demostrarse dentro del primer caso.

## 7. Decisiones técnicas posteriores

Se eligió Groq como proveedor principal del LLM. El modelo predeterminado es `openai/gpt-oss-120b` y puede configurarse. Los contratos y responsabilidades propuestos para la primera versión están en el [diseño técnico](diseno_tecnico_agente_atencion_quejas.md).
