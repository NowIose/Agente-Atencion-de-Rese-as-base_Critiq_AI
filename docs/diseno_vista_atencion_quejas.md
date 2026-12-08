# Diseño de la vista «Atención de quejas»

## Ubicación y propósito

La cabecera de CritiqAI tendrá un enlace destacado **«Abrir agente de atención»**. El enlace abre una pantalla propia para el vendedor, con el título **«Agente de atención de quejas»** y un enlace **«Volver a CritiqAI»**. La pantalla del agente no muestra las pestañas de análisis, archivo, historial y modelo de la aplicación base.

El agente es un módulo distinto en la experiencia de uso, aunque se sirve desde el mismo frontend y backend. Usa la predicción de CritiqAI como herramienta. Para que la vista pueda abrirse directamente sin añadir otro servidor, la primera implementación puede usar una URL como `/?vista=agente`.

## Estructura visual

```text
Cabecera de CritiqAI: [Abrir agente de atención →]

┌──────── Agente de atención de quejas · [← Volver a CritiqAI] ────────┐
│ Herramienta de apoyo: clasificador de CritiqAI                       │
├──────────────────────────────┬────────────────────────────────────────┤
│ 1. Solicitud de atención     │ 2. Resultado del agente            │
│                             │                                    │
│ Qué necesitas hacer         │ Ruta elegida / pregunta / aviso    │
│ Reseña del cliente          │ Predicción real de CritiqAI        │
│ Producto (opcional)         │ Problema y evidencia               │
│ Soluciones autorizadas      │ Acción sugerida                    │
│ (opcional)                  │ Borrador de respuesta              │
│ [Analizar y proponer]       │ [Ver pasos del agente]             │
└──────────────────────────────┴────────────────────────────────────┘
```

En pantallas estrechas, el resultado aparece debajo del formulario. El módulo mantiene las tipografías y el vínculo de navegación con CritiqAI. La cabecera conserva el gris oscuro plano del diseño inicial y una línea superior azul, coral, ámbar y verde. El icono es circular, con fondo blanco y una silueta sencilla de una persona con audífono y micrófono en esos cuatro colores. Las superficies y estados del cuerpo usan la paleta multicolor sin cambiar el flujo.

## Panel de entrada

| Elemento | Comportamiento |
|---|---|
| **Solicitud** | Texto breve con un valor inicial como «Ayúdame a atender esta reseña». El vendedor puede cambiarlo. |
| **Reseña del cliente** | Área de texto con contador y máximo de 5000 caracteres. Se permite enviar una solicitud sin reseña para mostrar la ruta `pedir_informacion`. |
| **Producto** | Campo opcional para personalizar la propuesta. |
| **Soluciones autorizadas** | Campo opcional, una opción por línea, hasta cinco. No se sugieren devoluciones ni compensaciones no proporcionadas. |
| **Botón principal** | «Analizar y proponer»; muestra «Analizando…» y evita envíos duplicados mientras espera. |
| **Ejemplo** | Botón que rellena una reseña de queja para facilitar la demostración. |

## Panel de resultado

El panel comienza vacío, con una indicación breve de lo que aparecerá al enviar la solicitud. Después muestra solo los datos que corresponden a la ruta recibida:

| Ruta | Elementos visibles |
|---|---|
| `pedir_informacion` | Pregunta concreta del agente. El formulario permanece editable para completar la solicitud. |
| `fuera_de_alcance` | Explicación del alcance. Sin predicción ni borrador. |
| `sin_queja` | Resultado real de CritiqAI y explicación de por qué no se abrió una atención. |
| `queja_detectada` | Resultado real, problema, fragmento de evidencia, acción sugerida y borrador. Se indica que el borrador aún no está registrado ni aprobado en esta fase. |
| Error | Mensaje claro del backend. Nunca se presenta una predicción supuesta. |

La predicción se presenta como apoyo del agente, con sentimiento y confianza. No se confunde con una decisión comercial. Un bloque desplegable **«Ver pasos del agente»** muestra la ruta elegida, la herramienta solicitada, su resultado o error y el identificador de solicitud; sirve para la explicación durante la defensa sin recargar el panel principal.

## Evolución en la fase de casos

Al incorporar persistencia se añadirá una sección **«Casos de atención» dentro de la pantalla del agente**, con el identificador y estado de cada caso, versiones del borrador y controles para **corregir, aprobar y cerrar**. Esos controles no se mostrarán como funcionales hasta que existan las rutas y el registro correspondientes. Aprobar el borrador y cerrar la atención serán acciones distintas.

## Criterios de aceptación de la vista inicial

1. El vendedor puede abrir la pantalla del agente desde un enlace de la cabecera y volver a CritiqAI.
2. La pantalla del agente tiene encabezado propio y no mezcla su navegación con las pestañas de análisis de CritiqAI.
3. Cada una de las cuatro rutas del agente produce una presentación distinta y comprensible.
4. La predicción real aparece cuando el backend la devuelve; la vista no la calcula ni la inventa.
5. Los errores y la espera son visibles; no se permite enviar dos veces la misma solicitud mientras está en curso.
6. La traza se puede inspeccionar y la vista funciona tanto en escritorio como en móvil.
