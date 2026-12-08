import "./agente.css";
import IconoAgente from "./IconoAgente.jsx";

export default function MarcoAgente({ titulo, descripcion, enlace, textoEnlace, children }) {
  return <div className="agente-app">
    <header className="agente-cabecera">
      <div className="agente-ancho agente-cabecera__interior">
        <div>
          <div className="agente-cabecera__superior"><a href="/?vista=analizar">← Volver a CritiqAI</a><span>|</span><small>Módulo vinculado a CritiqAI</small></div>
          <div className="agente-cabecera__titulo"><span className="agente-logo"><IconoAgente /></span><h1>{titulo}</h1></div>
          <p>{descripcion}</p>
        </div>
        <nav aria-label="Navegación del agente"><a className="agente-cabecera__boton" href={enlace}>{textoEnlace}</a></nav>
      </div>
    </header>
    <main className="agente-ancho agente-main">{children}</main>
  </div>;
}
