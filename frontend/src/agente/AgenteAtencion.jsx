import { useState } from "react";
import { apiAgente } from "./api.js";
import MarcoAgente from "./MarcoAgente.jsx";
import EventosAgente from "./EventosAgente.jsx";
import Propuestas from "./Propuestas.jsx";
import ProcesoAgente from "./ProcesoAgente.jsx";
import ContextoPropuestas from "./ContextoPropuestas.jsx";

const ejemplo = "El paquete llegó con la pantalla rayada y aunque escribí hace dos días nadie responde. Necesito saber si lo van a cambiar.";
const nombres = { pedir_informacion: "Necesito más información", fuera_de_alcance: "Solicitud fuera del alcance", sin_queja: "No se identificó una queja" };

export default function AgenteAtencion() {
  const [solicitud, setSolicitud] = useState("Preparar una respuesta cordial a esta reseña");
  const [resena, setResena] = useState("");
  const [producto, setProducto] = useState("");
  const [tipoProducto, setTipoProducto] = useState("");
  const [soluciones, setSoluciones] = useState("");
  const [resultado, setResultado] = useState(null);
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);
  const [copiado, setCopiado] = useState(false);
  const [seleccionada, setSeleccionada] = useState(null);
  const [seleccionando, setSeleccionando] = useState(false);
  const [eventos, setEventos] = useState([]);
  const [iniciado, setIniciado] = useState(false);
  const [entradaAnalizada, setEntradaAnalizada] = useState(null);

  async function enviar(evento) {
    evento.preventDefault();
    setError(""); setResultado(null); setSeleccionada(null); setEventos([]); setIniciado(true); setCargando(true);
    try {
      const lista = soluciones.split("\n").map((s) => s.trim()).filter(Boolean);
      const entrada = { solicitud, resena, producto, tipo_producto: tipoProducto, soluciones_autorizadas: lista };
      setEntradaAnalizada(entrada);
      setResultado(await apiAgente.atenderEnVivo(
        entrada,
        (eventoAgente) => setEventos((anteriores) => [...anteriores, eventoAgente]),
      ));
    } catch (e) { setError(e.message); }
    finally { setCargando(false); }
  }

  async function copiar(texto) {
    try { await navigator.clipboard.writeText(texto); setCopiado(true); setTimeout(() => setCopiado(false), 1800); }
    catch { setError("No se pudo copiar el borrador. Selecciona el texto manualmente."); }
  }

  async function elegir(indice) {
    setSeleccionando(true); setError("");
    try {
      const caso = await apiAgente.seleccionar(resultado.caso_id, indice);
      setSeleccionada(caso.opcion_elegida);
      setResultado((anterior) => ({ ...anterior, borrador: caso.borrador, revision: "pendiente_revision" }));
    } catch (e) { setError(e.message); }
    finally { setSeleccionando(false); }
  }

  return <MarcoAgente titulo="Agente de atención de quejas" descripcion="Prepara respuestas claras a partir del análisis de CritiqAI." enlace="/?vista=casos" textoEnlace="Casos de atención">
    <div className="agente-grid">
      <section className="agente-tarjeta" aria-labelledby="solicitud-titulo">
        <header className="agente-seccion-cabecera"><h2 id="solicitud-titulo">Solicitud de atención</h2><p>Indica tu objetivo y pega la reseña del cliente para preparar tres respuestas posibles.</p></header>
        <form className="agente-formulario" onSubmit={enviar}>
          <label>¿Qué necesitas hacer?<input required maxLength={1000} value={solicitud} onChange={(e) => setSolicitud(e.target.value)} placeholder="Ej. Redactar una respuesta cordial" /></label>
          <label>Reseña del cliente <span className="agente-contador">{resena.length} / 5000</span><textarea required rows={6} maxLength={5000} value={resena} onChange={(e) => setResena(e.target.value)} placeholder="Pega aquí el comentario o la queja del cliente..." /></label>
          <div className="agente-ejemplo">Probar con: <button type="button" onClick={() => setResena(ejemplo)}>«Llegó con la pantalla rayada y nadie responde»</button></div>
          <label>Producto <small>Opcional</small><input maxLength={200} value={producto} onChange={(e) => setProducto(e.target.value)} placeholder="Nombre o modelo del producto" /></label>
          <label>Tipo de producto <small>Opcional</small><input maxLength={100} value={tipoProducto} onChange={(e) => setTipoProducto(e.target.value)} placeholder="Ej. Auriculares, ropa, electrodoméstico" /></label>
          <details className="agente-desplegable"><summary>Soluciones que puedes ofrecer <small>Opcional</small></summary><p>Escribe una solución autorizada por línea. Revisa las propuestas antes de aprobarlas.</p><textarea rows={3} value={soluciones} onChange={(e) => setSoluciones(e.target.value)} placeholder="Ej. Cambio por unidad nueva sin costo" /></details>
          <button className="agente-boton agente-boton--principal" disabled={cargando} type="submit">{cargando ? "Analizando…" : "Analizar y proponer"}</button>
        </form>
      </section>
      <section className="agente-tarjeta" aria-labelledby="resultado-titulo" aria-live="polite">
        <header className="agente-seccion-cabecera"><h2 id="resultado-titulo">Resultado del agente</h2><p>Sigue los pasos y revisa las respuestas antes de elegir una.</p></header>
        {iniciado && <ProcesoAgente eventos={eventos} cargando={cargando} error={error} resultado={resultado} />}
        {!cargando && error && !resultado && <div className="agente-estado agente-estado--error"><h3>No se pudo completar el análisis</h3><p>{error}</p></div>}
        {!cargando && !error && !resultado && <div className="agente-vacio"><h3>Listo para analizar la reseña</h3><p>Completa el formulario y pulsa «Analizar y proponer».</p></div>}
        {!cargando && resultado && resultado.tipo !== "queja_detectada" && <div className="agente-estado"><span className="agente-insignia">{nombres[resultado.tipo]}</span><p>{resultado.mensaje}</p>{resultado.prediccion && <p>CritiqAI: {resultado.prediccion.sentimiento} · {(resultado.prediccion.confianza * 100).toFixed(1)} %</p>}</div>}
        {!cargando && resultado?.tipo === "queja_detectada" && <div className="agente-resultado">
          <div className="agente-resumen"><div><small>Ruta elegida</small><strong>{resultado.ruta.replaceAll("_", " ")}</strong></div><div><small>Sentimiento y confianza (CritiqAI)</small><strong><span className={`agente-insignia agente-insignia--${resultado.prediccion.sentimiento}`}>{resultado.prediccion.sentimiento}</span> {(resultado.prediccion.confianza * 100).toFixed(1)} %</strong></div></div>
          <div><small>Problema detectado y evidencia</small><p>{resultado.problema}</p><blockquote>{resultado.evidencia}</blockquote></div>
          <div><small>Acción sugerida</small><p>{resultado.accion_sugerida}</p></div>
          <ContextoPropuestas producto={entradaAnalizada?.producto} tipoProducto={entradaAnalizada?.tipo_producto} sentimiento={resultado.prediccion.sentimiento} confianza={resultado.prediccion.confianza} soluciones={entradaAnalizada?.soluciones_autorizadas} />
          {resultado.propuestas?.length > 0 ? <Propuestas propuestas={resultado.propuestas} seleccionada={seleccionada} onSeleccionar={elegir} onCopiar={seleccionada !== null ? copiar : undefined} procesando={seleccionando} /> : <div className="agente-borrador"><div className="agente-borrador__cabecera"><strong>Borrador de respuesta</strong><button type="button" className="agente-boton agente-boton--principal" onClick={() => copiar(resultado.borrador)}>{copiado ? "Copiado" : "Copiar borrador"}</button></div><p>{resultado.borrador}</p></div>}
          {copiado && <p role="status" className="agente-mensaje">Borrador copiado.</p>}
          {error && <p role="alert" className="agente-mensaje agente-mensaje--error">{error}</p>}
          {resultado.caso_id && <a className="agente-enlace" href={`/?vista=casos&caso=${resultado.caso_id}`}>Ver caso CAS-{String(resultado.caso_id).padStart(4, "0")} →</a>}
          <EventosAgente eventos={eventos.length ? eventos : resultado.traza} />
        </div>}
      </section>
    </div>
  </MarcoAgente>;
}
