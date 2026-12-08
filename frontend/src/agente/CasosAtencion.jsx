import { useEffect, useState } from "react";
import { apiAgente } from "./api.js";
import MarcoAgente from "./MarcoAgente.jsx";
import EventosAgente from "./EventosAgente.jsx";
import Propuestas from "./Propuestas.jsx";
import ContextoPropuestas from "./ContextoPropuestas.jsx";

const estados = { pendiente_seleccion: "Pendiente de selección", pendiente_revision: "Pendiente de revisión", correccion_solicitada: "Corrección solicitada", borrador_aprobado: "Borrador aprobado", cerrada: "Atención cerrada" };
const claseEstado = { pendiente_seleccion: "agente-insignia--espera", pendiente_revision: "agente-insignia--revision", correccion_solicitada: "agente-insignia--correccion", borrador_aprobado: "agente-insignia--aprobado", cerrada: "agente-insignia--cerrada" };
const etiqueta = (id) => `CAS-${String(id).padStart(4, "0")}`;

export default function CasosAtencion() {
  const [casos, setCasos] = useState([]);
  const [seleccionado, setSeleccionado] = useState(null);
  const [detalle, setDetalle] = useState(null);
  const [comentario, setComentario] = useState("");
  const [corrigiendo, setCorrigiendo] = useState(false);
  const [cargando, setCargando] = useState(true);
  const [procesando, setProcesando] = useState(false);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState("");

  async function refrescar(preferido) {
    const lista = await apiAgente.listar();
    setCasos(lista);
    const id = preferido ?? seleccionado ?? lista[0]?.id;
    if (id && lista.some((caso) => caso.id === id)) {
      setSeleccionado(id);
      setDetalle(await apiAgente.detalle(id));
    } else { setDetalle(null); setSeleccionado(null); }
  }

  useEffect(() => {
    const preferido = Number(new URLSearchParams(window.location.search).get("caso")) || null;
    refrescar(preferido).catch((e) => setError(e.message)).finally(() => setCargando(false));
  }, []);

  async function elegir(id) {
    setSeleccionado(id); setError(""); setAviso(""); setCorrigiendo(false);
    try { setDetalle(await apiAgente.detalle(id)); } catch (e) { setError(e.message); }
  }

  async function copiar(texto) {
    try { await navigator.clipboard.writeText(texto); setAviso("Borrador copiado."); }
    catch { setError("No se pudo copiar el borrador."); }
  }

  async function accion(tipo, indice = null) {
    setProcesando(true); setError(""); setAviso("");
    try {
      if (tipo === "corregir") await apiAgente.corregir(seleccionado, comentario.trim());
      if (tipo === "seleccionar") await apiAgente.seleccionar(seleccionado, indice);
      if (tipo === "aprobar") await apiAgente.aprobar(seleccionado);
      if (tipo === "cerrar") await apiAgente.cerrar(seleccionado);
      await refrescar(seleccionado);
      setCorrigiendo(false); setComentario("");
      setAviso(tipo === "seleccionar" ? "Respuesta elegida. Revisa el borrador antes de aprobarlo." : tipo === "corregir" ? "Nuevo borrador listo para revisión." : tipo === "aprobar" ? "Borrador aprobado para uso manual." : "Atención cerrada.");
    } catch (e) { setError(e.message); }
    finally { setProcesando(false); }
  }

  return <MarcoAgente titulo="Casos de atención" descripcion="Revisa borradores, solicita ajustes y decide cómo cerrar cada caso." enlace="/?vista=agente" textoEnlace="Nueva solicitud">
    <div className="agente-grid agente-grid--casos">
      <section className="agente-tarjeta" aria-labelledby="lista-casos"><header className="agente-seccion-cabecera agente-seccion-cabecera--fila"><h2 id="lista-casos">Casos registrados</h2><small>{casos.length} casos</small></header>
        {cargando && <p>Cargando casos…</p>}
        {!cargando && !casos.length && <div className="agente-vacio"><p>Aún no hay casos registrados.</p><a className="agente-enlace" href="/?vista=agente">Crear una solicitud →</a></div>}
        <div className="agente-lista">{casos.map((caso) => <button type="button" className={`agente-caso ${seleccionado === caso.id ? "agente-caso--activo" : ""}`} key={caso.id} onClick={() => elegir(caso.id)} aria-current={seleccionado === caso.id ? "true" : undefined}><span className="agente-caso__fila"><code>{etiqueta(caso.id)}</code><span className={`agente-insignia ${claseEstado[caso.estado] || ""}`}>{estados[caso.estado]}</span></span><strong>{caso.problema}</strong><small>{caso.producto || "Sin producto indicado"}</small></button>)}</div>
      </section>
      <section className="agente-tarjeta" aria-labelledby="detalle-caso">
        {!detalle && <div className="agente-vacio"><h2 id="detalle-caso">Detalle del caso</h2><p>Selecciona un caso para revisar su borrador.</p></div>}
        {detalle && <>
          <header className="agente-seccion-cabecera"><div className="agente-caso__fila"><code>{etiqueta(detalle.id)}</code><span className={`agente-insignia ${claseEstado[detalle.estado] || ""}`}>{estados[detalle.estado]}</span></div><h2 id="detalle-caso">{detalle.problema}</h2><p>{detalle.producto ? `Producto: ${detalle.producto}` : "Producto no indicado"}{detalle.tipo_producto ? ` · Tipo: ${detalle.tipo_producto}` : ""} · <span className={`agente-insignia agente-insignia--${detalle.sentimiento}`}>{detalle.sentimiento}</span> {(detalle.confianza * 100).toFixed(1)} %</p></header>
          <div className="agente-detalle"><div><small>Reseña del cliente</small><blockquote>{detalle.resena}</blockquote></div><div><small>Acción sugerida</small><p>{detalle.accion_sugerida}</p></div>
            {detalle.propuestas?.length > 0 && <ContextoPropuestas producto={detalle.producto} tipoProducto={detalle.tipo_producto} sentimiento={detalle.sentimiento} confianza={detalle.confianza} soluciones={detalle.soluciones_autorizadas} />}
            {detalle.propuestas?.length > 0 && <Propuestas propuestas={detalle.propuestas} seleccionada={detalle.opcion_elegida} onSeleccionar={detalle.estado === "pendiente_seleccion" ? (indice) => accion("seleccionar", indice) : undefined} onCopiar={detalle.borradores[0]?.version === 1 ? copiar : undefined} procesando={procesando} etiquetaSeleccionada={detalle.borradores[0]?.version > 1 ? "Opción inicial" : "Elegida"} />}
            {detalle.borrador && (!detalle.propuestas?.length || detalle.borradores[0]?.version > 1) && <div className="agente-borrador"><div className="agente-borrador__cabecera"><strong>Borrador elegido para revisión</strong><small>Versión {detalle.borradores[0]?.version} · Sin envío automático</small></div><p>{detalle.borrador}</p><button className="agente-boton agente-boton--secundario" onClick={() => copiar(detalle.borrador)}>Copiar borrador</button></div>}
            {detalle.estado !== "cerrada" && <div className="agente-acciones"><div className="agente-acciones__fila"><button className="agente-boton agente-boton--secundario" disabled={procesando || detalle.estado === "pendiente_seleccion"} onClick={() => setCorrigiendo(!corrigiendo)}>Pedir corrección</button><button className="agente-boton agente-boton--principal" disabled={procesando || detalle.estado !== "pendiente_revision"} onClick={() => accion("aprobar")}>Aprobar borrador</button><button className="agente-boton agente-boton--terciario" disabled={procesando || detalle.estado !== "borrador_aprobado"} onClick={() => accion("cerrar")}>Cerrar atención</button></div><small>{detalle.estado === "pendiente_seleccion" ? "Elige una de las respuestas antes de solicitar correcciones o aprobar." : "Aprobar deja el borrador listo para copiar. Cerrar archiva el caso aprobado; ninguna acción envía mensajes."}</small></div>}
            {corrigiendo && detalle.estado !== "cerrada" && <form className="agente-correccion" onSubmit={(e) => { e.preventDefault(); accion("corregir"); }}><label>¿Qué debe cambiar el agente?<textarea required minLength={5} maxLength={1000} rows={3} value={comentario} onChange={(e) => setComentario(e.target.value)} placeholder="Ej. Usa un tono más breve y evita prometer fechas." /></label><button className="agente-boton agente-boton--principal" disabled={procesando}>{procesando ? "Corrigiendo…" : "Generar corrección"}</button></form>}
            {detalle.borradores.length > 1 && <details className="agente-desplegable"><summary>Versiones anteriores</summary>{detalle.borradores.slice(1).map((b) => <div key={b.id}><small>Versión {b.version}</small><p>{b.texto}</p></div>)}</details>}
            <EventosAgente eventos={detalle.eventos} etiqueta="Ver eventos del caso" />
          </div>
        </>}
        {error && <p role="alert" className="agente-mensaje agente-mensaje--error">{error}</p>}
        {aviso && <p role="status" className="agente-mensaje">{aviso}</p>}
      </section>
    </div>
  </MarcoAgente>;
}
