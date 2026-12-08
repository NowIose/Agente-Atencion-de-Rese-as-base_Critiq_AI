# Plan de construcción: agente de atención de quejas

**Estado actual:** fases 1 a 4 implementadas; la **fase 5** es la siguiente. Este archivo es el tablero de avance.

## Flujo que debemos conservar

```text
Vendedor → vista React → API del agente → Groq decide ruta
                                      ├─ pedir información / fuera de alcance
                                      └─ solicitar clasificar_resena
                                         → CritiqAI predice → Groq interpreta
                                         → caso abierto + tres respuestas propuestas
                                         → vendedor elige una respuesta
                                         → vendedor corrige o aprueba el borrador
                                         → vendedor cierra la atención
```

La consulta real al clasificador, el registro de la ruta y la revisión humana son partes obligatorias del resultado final. La clave de Groq permanece en el backend. El modelo de CritiqAI se reutiliza sin reentrenar.

## Fases y criterios de finalización

| Fase | Estado | Entregable comprobable |
|---|---|---|
| 0. Diseño | **Terminado** | Caso de uso, flujo, patrones, arquitectura y contratos documentados. |
| 1. Base del agente | **Implementada** | Configuración de Groq y herramienta `clasificar_resena` que usa la predicción existente. |
| 2. Orquestación y API | **Implementada** | Router del LLM, límite de llamadas, salidas validadas y ruta inicial en `api/agente/`. |
| 3. Vista inicial | **Implementada** | Formulario de atención y presentación de las rutas y del borrador en una vista propia. |
| 4. Casos y revisión | **Implementada** | SQLite guarda casos, borradores y eventos; el vendedor consulta, corrige, aprueba y cierra desde la web. |
| 5. Evidencia y entrega | Pendiente | Cinco casos reproducibles, informe breve, instrucciones de ejecución y defensa de dos minutos. |

### Fase 1 — Base del agente

- [x] Elegir `openai/gpt-oss-120b` como modelo predeterminado de Groq y permitir cambiarlo con `GROQ_MODEL`.
- [x] Incorporar el cliente de Groq y documentar `GROQ_API_KEY` sin guardar la clave en Git.
- [x] Crear `agente/herramientas/` con el contrato de `clasificar_resena`.
- [x] Conectar la herramienta al `ServicioModelo.predecir` existente y devolver sentimiento, confianza y demás campos reales.
- [x] Definir errores explícitos cuando el clasificador no está cargado o no puede procesar el texto.

**Criterio de salida:** el backend puede invocar la herramienta con una reseña válida y obtener la predicción del modelo base; un fallo produce un error explícito. Todavía no hace falta una pantalla nueva.

### Fase 2 — Orquestación y API

- [x] Crear `agente/` para el flujo del LLM: elegir ruta, solicitar la herramienta, interpretar su resultado y producir una salida estructurada.
- [x] Permitir como máximo dos llamadas a Groq y una al clasificador por solicitud nueva.
- [x] Definir rutas `pedir_informacion`, `fuera_de_alcance`, `sin_queja` y `queja_detectada`.
- [x] Crear esquemas y endpoint inicial en `api/agente/`, montados en la aplicación FastAPI existente.
- [x] Registrar temporalmente la traza de decisiones y errores en la respuesta y los logs hasta incorporar el almacenamiento persistente de la fase 4.

**Criterio de salida:** una petición HTTP válida obtiene una respuesta basada en la predicción real; las otras rutas y los fallos tienen respuestas claras. La API aún puede devolver un borrador sin `caso_id` durante esta fase.

### Fase 3 — Vista inicial

Diseño de elementos y estados: [vista «Atención de quejas»](diseno_vista_atencion_quejas.md).

- [x] Añadir en la cabecera un enlace a la pantalla propia del agente y un enlace de regreso a CritiqAI.
- [x] Crear la pantalla «Agente de atención de quejas» en React y su llamada al endpoint del agente.
- [x] Mostrar la ruta tomada, predicción, problema, acción y borrador cuando correspondan.
- [x] Mostrar preguntas y errores sin presentar resultados inventados.

**Criterio de salida:** el vendedor puede iniciar y observar el flujo desde la aplicación web existente. La lista de casos llegará en la fase 4.

### Fase 4 — Casos y revisión humana

- [x] Añadir almacenamiento separado para casos, versiones de borrador y eventos en `db/`.
- [x] Crear un caso abierto solo para una queja concreta con predicción real; devolver su ID.
- [x] Completar en `api/agente/` las rutas para listar, consultar, revisar y cerrar casos.
- [x] Añadir en React la lista de casos y las acciones de corregir, aprobar y cerrar.
- [x] Conservar versiones anteriores y decisiones humanas; aprobar no cierra el caso ni envía mensajes.
- [x] Mostrar un error si falla el guardado y no afirmar que existe un caso que no se persistió.

**Criterio de salida:** un caso creado puede abrirse de nuevo tras reiniciar la aplicación; sus cambios y su estado se conservan. La revisión humana tiene un efecto visible y registrado.

### Fase 5 — Evidencias y entrega

- [ ] Documentar los cinco escenarios exigidos: uso del clasificador, otra ruta, falta de información, fuera de alcance y fallo de predicción.
- [ ] Para cada escenario guardar entrada, esperado, observado y registro de ejecución.
- [ ] Completar el informe con diagrama, justificación de los tres patrones y matriz de casos.
- [ ] Actualizar README con instalación, configuración de Groq y ejecución de la aplicación.
- [ ] Preparar una demostración de hasta dos minutos y declarar el uso de asistentes de IA.

**Criterio de salida:** otra persona puede clonar el repositorio, configurarlo, ejecutar el agente y reproducir las evidencias.

## Seguimiento de Docker y puesta en marcha

- [x] Copiar `agente/` en la imagen del backend.
- [x] Instalar `groq` y `python-dotenv` desde `requirements.txt`.
- [x] Excluir `.env` del contexto de Docker y de Git; pasar `GROQ_API_KEY` y `GROQ_MODEL` como variables al contenedor `app`.
- [x] Al incorporar SQLite para casos, montar un volumen persistente para el directorio de datos.
- [ ] Decidir si el healthcheck debe informar también el estado del agente sin exponer la clave.
- [ ] Verificar el flujo completo con `docker compose up --build` cuando existan frontend y persistencia.

## Referencias internas

- [Caso de uso y reglas](modelamiento_agente_atencion_quejas.md)
- [Contratos y arquitectura](diseno_tecnico_agente_atencion_quejas.md)
- [Diseño de la vista](diseno_vista_atencion_quejas.md)
- [Plan inicial](../PLAN_AGENTE_ATENCION_QUEJAS.md)
- [Evidencia de las pruebas reales](evidencia_pruebas_agente.md)

## Registro de avance

| Fecha | Fase | Cambio | Commit |
|---|---|---|---|
| 2026-12-07 | 0 | Caso de uso, flujo y diseño técnico definidos. | Pendiente de registrar |
| 2026-12-07 | 1 | Cliente de Groq configurable y herramienta conectada al modelo real. | Pendiente de registrar |
| 2026-12-07 | 2 | Router y Tool use expuestos por `POST /api/agente/atenciones`; comprobación con Groq simulado. | Pendiente de registrar |
| 2026-12-07 | 3 | Vista propia del agente conectada a la API, con resultado y estados reales. | Pendiente de registrar |
| 2026-12-07 | 4 | Casos, versiones y eventos persistidos; revisión, aprobación y cierre desde la web. | Pendiente de registrar |
| 2026-12-07 | 4 | Tres propuestas por tipo de producto y selección humana antes de aprobar. | Pendiente de registrar |
