const fases = [
  { id: "ruta", titulo: "Groq decide la ruta", clase: "LLM" },
  { id: "herramienta", titulo: "CritiqAI clasifica la reseña", clase: "Herramienta: clasificar_resena" },
  { id: "propuestas", titulo: "Groq interpreta la reseña", clase: "LLM" },
  { id: "guardado", titulo: "Se guarda el caso", clase: "Aplicación" },
];

function calcularEstados(eventos, cargando, error, resultado) {
  const estados = Object.fromEntries(fases.map((fase) => [fase.id, "pendiente"]));
  estados.ruta = "activo";
  for (const evento of eventos) {
    const datos = evento.datos || {};
    if (evento.paso === "ruta") {
      estados.ruta = "completo";
      if (datos.tipo === "clasificar_y_atender") estados.herramienta = "activo";
      else { estados.herramienta = "omitido"; estados.propuestas = "omitido"; estados.guardado = "omitido"; }
    }
    if (evento.paso === "herramienta_solicitada") estados.herramienta = "activo";
    if (evento.paso === "herramienta_resultado") { estados.herramienta = "completo"; estados.propuestas = "activo"; }
    if (evento.paso === "redaccion_iniciada") estados.propuestas = "activo";
    if (evento.paso === "ruta_final" && datos.tipo !== "queja_detectada") { estados.propuestas = "completo"; estados.guardado = "omitido"; }
    if (evento.paso === "propuesta_generada") { estados.propuestas = "completo"; estados.guardado = "activo"; }
    if (evento.paso === "caso_guardado") estados.guardado = "completo";
    if (evento.paso === "error") {
      const activa = fases.find((fase) => estados[fase.id] === "activo");
      if (activa) estados[activa.id] = "error";
    }
  }
  if (error && !resultado) {
    const activa = fases.find((fase) => estados[fase.id] === "activo");
    if (activa) estados[activa.id] = "error";
  }
  if (!cargando && resultado && !resultado.caso_id && estados.guardado === "pendiente") estados.guardado = "omitido";
  return estados;
}

const simbolos = { completo: "✓", omitido: "—", error: "!" };

function detalleFase(fase, estado, eventos) {
  const buscar = (paso) => eventos.find((evento) => evento.paso === paso)?.datos || {};
  if (fase.id === "ruta" && estado === "completo") {
    const ruta = buscar("ruta").tipo;
    return ruta === "clasificar_y_atender" ? "Groq eligió analizar la reseña" : `Groq eligió ${ruta?.replaceAll("_", " ") || "otra ruta"}`;
  }
  if (fase.id === "herramienta" && estado === "completo") {
    const datos = buscar("herramienta_resultado");
    return `${datos.sentimiento || "Resultado recibido"}${typeof datos.confianza === "number" ? ` · ${(datos.confianza * 100).toFixed(1)} % de confianza` : ""}`;
  }
  if (fase.id === "propuestas" && estado === "completo") {
    const opciones = buscar("propuesta_generada").opciones;
    return opciones ? `${opciones} respuestas preparadas` : "Interpretación terminada; no se requerían propuestas";
  }
  if (fase.id === "guardado" && estado === "completo") return `Caso CAS-${String(buscar("caso_guardado").caso_id || "?").padStart(4, "0")} registrado`;
  return `${fase.clase} · ${estado === "activo" ? "en curso" : estado === "omitido" ? "no requerido" : estado === "error" ? "interrumpido" : "pendiente"}`;
}

export default function ProcesoAgente({ eventos, cargando, error, resultado }) {
  const estados = calcularEstados(eventos, cargando, error, resultado);
  return <div className="agente-proceso" aria-live="polite" aria-label="Avance de la atención">
    <strong>Proceso del agente</strong>
    <ol>{fases.map((fase, indice) => <li key={fase.id} className={`agente-proceso__paso agente-proceso__paso--${estados[fase.id]}`}>
      <span className="agente-proceso__indicador" aria-hidden="true">{estados[fase.id] === "activo" ? <span className="agente-proceso__giro" /> : simbolos[estados[fase.id]] || indice + 1}</span>
      <span><span className="agente-proceso__titulo">{fase.titulo}</span><small>{detalleFase(fase, estados[fase.id], eventos)}</small></span>
    </li>)}</ol>
  </div>;
}
