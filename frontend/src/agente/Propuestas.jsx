export default function Propuestas({ propuestas, seleccionada, onSeleccionar, onCopiar, procesando = false, etiquetaSeleccionada = "Elegida" }) {
  return <div className="agente-propuestas">
    <div><strong>Posibles respuestas al cliente</strong><p>Compara las opciones y elige una antes de aprobarla. Todas requieren revisión humana.</p></div>
    {propuestas.map((opcion, indice) => <article key={indice} className={`agente-propuesta ${seleccionada === indice ? "agente-propuesta--elegida" : ""}`}>
      <div className="agente-propuesta__cabecera"><strong>{indice + 1}. {opcion.titulo}</strong>{seleccionada === indice && <span className="agente-insignia">{etiquetaSeleccionada}</span>}</div>
      <div className="agente-propuesta__criterios"><div><small>Enfoque</small><span>{opcion.enfoque}</span></div>{opcion.hecho_resena && <div><small>Dato de la reseña</small><span>«{opcion.hecho_resena}»</span></div>}{opcion.solucion_autorizada && <div><small>Solución tomada como referencia</small><span>{opcion.solucion_autorizada}</span></div>}</div>
      <p>{opcion.borrador}</p>
      <div className="agente-propuesta__acciones">
        {seleccionada === null && onSeleccionar && <button type="button" className="agente-boton agente-boton--principal" disabled={procesando} onClick={() => onSeleccionar(indice)}>Elegir esta respuesta</button>}
        {onCopiar && seleccionada === indice && <button type="button" className="agente-boton agente-boton--secundario" onClick={() => onCopiar(opcion.borrador)}>Copiar</button>}
      </div>
    </article>)}
  </div>;
}
