const rutas = {
  clasificar_y_atender: "Analizar la reseña",
  pedir_informacion: "Pedir información",
  fuera_de_alcance: "Fuera de alcance",
  sin_queja: "Sin queja detectada",
  queja_detectada: "Queja detectada",
};

function descripcion(evento) {
  const datos = evento.datos || {};
  switch (evento.paso) {
    case "analisis_iniciado":
      return { titulo: "Análisis iniciado", detalle: "Groq recibió la solicitud para decidir la ruta." };
    case "ruta":
      return { titulo: "Ruta elegida", detalle: rutas[datos.tipo] || datos.tipo || "El agente eligió cómo continuar." };
    case "herramienta_solicitada":
      return { titulo: "Herramienta solicitada", detalle: datos.nombre === "clasificar_resena" ? "El agente consultó el clasificador de CritiqAI con la reseña original." : `Herramienta: ${datos.nombre || "desconocida"}.` };
    case "herramienta_resultado": {
      const sentimiento = datos.sentimiento || "sin resultado";
      const confianza = typeof datos.confianza === "number" ? `, confianza ${(datos.confianza * 100).toFixed(1)} %` : "";
      return { titulo: "Resultado de CritiqAI", detalle: `Sentimiento ${sentimiento}${confianza}. Esta clasificación se usó para preparar la respuesta.` };
    }
    case "redaccion_iniciada":
      return { titulo: "Interpretación iniciada", detalle: "Groq recibió la predicción real de CritiqAI para interpretar la reseña." };
    case "ruta_final":
      return { titulo: "Decisión final del agente", detalle: rutas[datos.tipo] || datos.tipo || "Se completó el análisis." };
    case "propuesta_generada":
      return { titulo: "Propuestas preparadas", detalle: `Problema: ${datos.problema || "no indicado"}. Evidencia: ${datos.evidencia || "no indicada"}. Acción sugerida: ${datos.accion_sugerida || "no indicada"}. ${datos.opciones ? `Se generaron ${datos.opciones} respuestas para selección.` : "El borrador quedó pendiente de revisión humana."}` };
    case "propuesta_seleccionada":
      return { titulo: "Respuesta elegida por el vendedor", detalle: `Opción ${datos.numero || "?"}: ${datos.titulo || "respuesta seleccionada"}. Quedó pendiente de aprobación.` };
    case "caso_guardado":
      return { titulo: "Caso guardado", detalle: `Se registró el caso CAS-${String(datos.caso_id || "?").padStart(4, "0")} con sus propuestas y eventos.` };
    case "correccion_solicitada":
      return { titulo: "Corrección solicitada por el vendedor", detalle: datos.comentario || "Se pidió ajustar el borrador." };
    case "borrador_corregido":
      return { titulo: "Nuevo borrador generado", detalle: datos.version ? `Versión ${datos.version} guardada para revisión.` : "Se guardó una nueva versión." };
    case "borrador_aprobado":
      return { titulo: "Borrador aprobado", detalle: "El vendedor aprobó el texto para copiarlo y usarlo manualmente. No se envió al cliente." };
    case "cerrada":
      return { titulo: "Atención cerrada", detalle: "El vendedor cerró el caso. No se envió ningún mensaje automáticamente." };
    case "error":
      return { titulo: "El flujo se detuvo", detalle: datos.mensaje || "Ocurrió un error durante el análisis." };
    default:
      return { titulo: evento.paso.replaceAll("_", " "), detalle: "Evento registrado por el agente." };
  }
}

export default function EventosAgente({ eventos, etiqueta = "Ver pasos del agente" }) {
  return <details className="agente-desplegable agente-eventos">
    <summary>{etiqueta} <small>{eventos.length} {eventos.length === 1 ? "evento" : "eventos"}</small></summary>
    <ol>{eventos.map((evento, indice) => {
      const { titulo, detalle } = descripcion(evento);
      return <li key={evento.id ?? indice}><strong>{titulo}</strong><p>{detalle}</p></li>;
    })}</ol>
  </details>;
}
