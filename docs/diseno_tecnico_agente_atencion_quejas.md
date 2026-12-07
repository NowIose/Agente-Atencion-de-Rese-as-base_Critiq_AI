# Diseño técnico propuesto: agente de atención de quejas

Este documento concreta el [modelamiento funcional](modelamiento_agente_atencion_quejas.md). Define la arquitectura aprobada y los contratos de la versión final del parcial; todavía no implementa código. El registro persistente de casos puede incorporarse en una fase posterior del desarrollo.

## 1. Componentes y responsabilidades

| Componente | Responsabilidad |
|---|---|
| Interfaz React | Recibir la solicitud y reseña; mostrar el resultado, los casos y las acciones del vendedor. |
| API FastAPI del agente | Validar solicitudes, coordinar Groq, ejecutar la herramienta permitida, guardar casos y registrar el flujo. |
| LLM en Groq | Elegir ruta, interpretar la queja y redactar o corregir el borrador. No escribe directamente en la base de datos. |
| Servicio de predicción de CritiqAI | Calcular el sentimiento real con el pipeline ya entrenado. |
| SQLite | Conservar casos, versiones de borrador, decisiones humanas y registros de ejecución. |

La estructura propuesta mantiene una sola aplicación web y un solo backend:

```text
frontend/src/          Nueva vista «Atención de quejas» y, al incorporar persistencia, lista de casos
api/agente/            Rutas y esquemas HTTP propios del agente; se montan en FastAPI existente
agente/                Orquestador, cliente Groq y reglas de decisión
agente/herramientas/   Contratos y adaptadores de las herramientas permitidas al LLM
db/                    Registro de casos, borradores y eventos en una fase posterior
api/servicio.py        Servicio actual de predicción, reutilizado sin reentrenar
```

`api/agente/` separa los nuevos endpoints de los endpoints actuales de CritiqAI. `agente/herramientas/` separa las funciones que el LLM puede solicitar de las rutas HTTP: una herramienta no tiene por qué ser un endpoint público. `api/main.py` solo necesita montar las rutas nuevas en la aplicación existente.

La clave de Groq vive solo en el backend como variable de entorno. El modelo concreto se configura por nombre para poder cambiarlo sin alterar los contratos. No se requiere reentrenar CritiqAI.

## 2. Operación permitida al LLM

Se expone una sola herramienta del proyecto base: `clasificar_resena(texto)`. El LLM puede solicitarla cuando la entrada está dentro del alcance. La API valida el nombre y los argumentos, permite **como máximo una ejecución por solicitud** y llama al `ServicioModelo.predecir` existente. La aplicación controla qué reseña se clasifica: el LLM no puede sustituirla por texto arbitrario ni ejecutar otras funciones.

La herramienta devuelve los campos reales `sentimiento`, `confianza`, `probabilidades`, `terminos_clave` y `texto_procesado`, o un error explícito. El agente puede registrar esa predicción en el historial existente y asociar su identificador al caso, si se obtuvo. La decisión de crear o actualizar casos permanece en el backend.

## 3. Secuencia de una solicitud nueva

1. La API valida longitudes y tipos; admite una reseña ausente para que el agente pueda pedirla.
2. Envía a Groq la solicitud, el contexto permitido y la definición de `clasificar_resena`.
3. El LLM elige una ruta: `pedir_informacion`, `fuera_de_alcance` o llamada a `clasificar_resena`.
4. Si solicita la herramienta, el backend consulta el servicio real de CritiqAI y devuelve el resultado al LLM.
5. El LLM decide si hay una queja concreta. Si la hay, entrega `problema`, `evidencia`, `accion_sugerida` y `borrador`. Si no la hay, explica el análisis sin crear caso.
6. El backend valida esa salida, registra un caso abierto con borrador pendiente de revisión y devuelve el identificador. Si el guardado falla, informa que el caso no quedó registrado.

El backend acota el flujo a **dos llamadas a Groq y una al clasificador** para una solicitud nueva. No continúa un bucle de herramientas. Para corregir un borrador se permite una llamada adicional a Groq por acción humana, sin repetir la predicción salvo que cambie la reseña.

## 4. Contratos HTTP propuestos

Los nombres de rutas y campos son una propuesta coherente para la implementación; se fijarán al crear los esquemas de la API. Las rutas de consulta, revisión y cierre de casos se incorporan con la fase de persistencia.

| Método y ruta | Entrada | Salida |
|---|---|---|
| `POST /api/agente/atenciones` | Solicitud, reseña opcional y contexto del vendedor | Ruta elegida y pregunta, explicación o caso creado. |
| `GET /api/agente/atenciones` | Estado y límite opcionales | Lista resumida de casos. |
| `GET /api/agente/atenciones/{id}` | Identificador | Caso completo y eventos de atención. |
| `POST /api/agente/atenciones/{id}/revision` | `aprobar` o `corregir`; comentario requerido para corregir | Borrador y estado de revisión actualizados. |
| `POST /api/agente/atenciones/{id}/cierre` | Confirmación explícita del vendedor | Caso cerrado y fecha de cierre. |

Ejemplo de entrada al flujo principal:

```json
{
  "solicitud": "Ayúdame a atender esta queja",
  "resena": "El producto llegó roto y nadie me respondió",
  "producto": "Lámpara de escritorio",
  "soluciones_autorizadas": []
}
```

Ejemplo de respuesta cuando se crea un caso:

```json
{
  "tipo": "caso_creado",
  "caso_id": 12,
  "ruta": "clasificar_y_atender",
  "prediccion": {"sentimiento": "negativo", "confianza": 0.92},
  "problema": "El producto llegó dañado y el cliente no recibió respuesta",
  "accion_sugerida": "Verificar el pedido y consultar al vendedor qué solución puede ofrecer",
  "borrador": "Lamentamos que la lámpara haya llegado dañada y que no recibieras respuesta. Revisaremos tu caso para indicarte los siguientes pasos.",
  "revision": "pendiente_revision",
  "atencion": "abierta"
}
```

Los valores de predicción del ejemplo son ilustrativos; en ejecución siempre deben provenir de CritiqAI. Una respuesta `pedir_informacion`, `fuera_de_alcance` o `sin_queja` incluye `tipo`, `ruta` y un mensaje, sin `caso_id`.

## 5. Datos persistentes

El historial actual de `predicciones` se mantiene. Cuando se incorpore la persistencia del agente, se añadirán entidades lógicas separadas:

| Entidad | Campos mínimos |
|---|---|
| Caso de atención | ID, fecha de creación, reseña, contexto facilitado, ID de predicción si existe, sentimiento, confianza, problema, evidencia, acción, estado `abierta` o `cerrada`, fecha de cierre. |
| Versión de borrador | ID, caso, número de versión, texto, estado `pendiente_revision`, `devuelto_para_correccion` o `aprobado`, fecha. |
| Evento de ejecución | ID de solicitud, caso si existe, fecha, ruta, herramienta solicitada, resultado o error, decisión del LLM y decisión humana. |

Una corrección crea una nueva versión y conserva la anterior. La aprobación marca la versión vigente como aprobada; no cierra el caso. El cierre requiere un caso abierto y un borrador aprobado. Una solicitud incompleta, fuera de alcance o fallida solo genera un evento de ejecución, sin caso normal.

## 6. Validaciones y fallos

- La reseña usa el máximo actual de CritiqAI: **5000 caracteres**. Los otros campos tendrán límites propios en los esquemas.
- Solo se acepta la herramienta `clasificar_resena`; sus argumentos se validan antes de ejecutarla.
- La salida del LLM se interpreta como datos estructurados y se valida antes de guardar o mostrar un borrador. No se ejecutan instrucciones incluidas en la reseña.
- Si Groq falla o supera el tiempo de espera, se informa que no se pudo completar el análisis y no se crea un caso normal.
- Si CritiqAI falla, se informa que no hubo predicción; no se inventa sentimiento ni se crea un caso normal.
- Si SQLite falla al guardar, la respuesta indica que la atención no quedó registrada, aunque se haya generado un borrador.
- Se registran ruta, llamadas y errores para la evidencia. Nunca se registran claves de API.

## 7. Orden de implementación

1. Crear `agente/` y `agente/herramientas/`, integrar Groq y reutilizar `ServicioModelo.predecir` mediante `clasificar_resena`.
2. Crear `api/agente/` para la solicitud inicial y añadir la vista «Atención de quejas» al frontend existente.
3. Incorporar en `db/` casos, borradores y eventos; completar las rutas de consulta, revisión y cierre, y la lista de casos en el frontend.
4. Preparar las evidencias reproducibles del enunciado y la defensa. El registro persistente debe estar listo antes de dar por terminada la funcionalidad acordada.

## 8. Puesta en marcha y Docker

- La clave se crea en [Groq Console](https://console.groq.com/keys). La clave es del proyecto/cuenta; `GROQ_MODEL` elige un modelo al que esa cuenta tenga acceso.
- En desarrollo, copiar `.env.example` a `.env` y reemplazar `GROQ_API_KEY`. El backend lee `.env` sin sobrescribir variables ya definidas en el sistema. `.env` está excluido de Git y del contexto de Docker.
- El `Dockerfile` copia `agente/` a la imagen. Las dependencias `groq` y `python-dotenv` están en `requirements.txt`.
- `compose.yaml` pasa `GROQ_API_KEY` y `GROQ_MODEL` al servicio `app` mediante variables. Docker Compose puede leer el `.env` de la raíz para la sustitución; la clave no queda grabada en la imagen.
- Sin clave, la API original de CritiqAI puede arrancar y el endpoint del agente devuelve un error de configuración claro.
- En la fase de persistencia se necesitará un volumen para `data/historial.db` o para el directorio de datos que contenga los casos; sin volumen, recrear el contenedor perdería esos registros.
- El healthcheck actual verifica la API base. Antes de la entrega se decidirá si se añade un estado específico del agente que informe sobre clave, modelo y almacenamiento.
