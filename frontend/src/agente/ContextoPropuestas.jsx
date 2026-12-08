export default function ContextoPropuestas({ producto, tipoProducto, sentimiento, confianza, soluciones }) {
  return <section className="agente-contexto" aria-label="Información usada para las propuestas">
    <h3>Información usada para redactar</h3>
    <div className="agente-contexto__datos">
      <div><small>Producto</small><span>{producto || "No indicado"}</span></div>
      <div><small>Tipo de producto</small><span>{tipoProducto || "No indicado"}</span></div>
      <div><small>Análisis de CritiqAI</small><span>{sentimiento || "Sin resultado"}{typeof confianza === "number" ? ` · ${(confianza * 100).toFixed(1)} % de confianza` : ""}</span></div>
      <div><small>Soluciones indicadas por el vendedor</small><span>{soluciones?.length ? soluciones.join("; ") : "Ninguna"}</span></div>
    </div>
    <p>En cada opción se indica el fragmento de la reseña que retoma y su enfoque. El vendedor debe revisar el texto antes de aprobarlo.</p>
  </section>;
}
