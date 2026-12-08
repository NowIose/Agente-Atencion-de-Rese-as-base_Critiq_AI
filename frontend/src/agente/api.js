const base = "/api/agente/atenciones";

async function pedir(ruta, opciones) {
  let respuesta;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch {
    throw new Error("No hay conexión con la API del agente.");
  }
  const datos = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) {
    const detalle = Array.isArray(datos.detalle) ? datos.detalle.join(" ") : datos.detalle;
    throw new Error(detalle || datos.error || `Error ${respuesta.status}`);
  }
  return datos;
}

const post = (datos) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos) });

async function atenderEnVivo(datos, onEvento) {
  let respuesta;
  try {
    respuesta = await fetch(`${base}/stream`, post(datos));
  } catch {
    throw new Error("No hay conexión con la API del agente.");
  }
  if (!respuesta.ok) {
    const cuerpo = await respuesta.json().catch(() => ({}));
    const detalle = Array.isArray(cuerpo.detalle) ? cuerpo.detalle.join(" ") : cuerpo.detalle;
    throw new Error(detalle || cuerpo.error || `Error ${respuesta.status}`);
  }
  if (!respuesta.body) throw new Error("El navegador no pudo recibir los eventos del agente.");

  const lector = respuesta.body.getReader();
  const decodificador = new TextDecoder();
  let acumulado = "";
  let resultado = null;

  function procesar(bloque) {
    const linea = bloque.split("\n").find((parte) => parte.startsWith("data: "));
    if (!linea) return;
    const mensaje = JSON.parse(linea.slice(6));
    if (mensaje.tipo === "paso") onEvento(mensaje.evento);
    if (mensaje.tipo === "resultado") resultado = mensaje.resultado;
    if (mensaje.tipo === "error") throw new Error(mensaje.error || "El agente no pudo completar la atención.");
  }

  while (true) {
    const { done, value } = await lector.read();
    acumulado += decodificador.decode(value, { stream: !done });
    let separador;
    while ((separador = acumulado.indexOf("\n\n")) !== -1) {
      procesar(acumulado.slice(0, separador));
      acumulado = acumulado.slice(separador + 2);
    }
    if (done) break;
  }
  if (!resultado) throw new Error("La transmisión terminó sin un resultado del agente.");
  return resultado;
}

export const apiAgente = {
  atender: (datos) => pedir(base, post(datos)),
  atenderEnVivo,
  listar: () => pedir(base),
  detalle: (id) => pedir(`${base}/${id}`),
  seleccionar: (id, indice) => pedir(`${base}/${id}/seleccionar`, post({ indice })),
  corregir: (id, comentario) => pedir(`${base}/${id}/correcciones`, post({ comentario })),
  aprobar: (id) => pedir(`${base}/${id}/aprobar`, post({})),
  cerrar: (id) => pedir(`${base}/${id}/cerrar`, post({})),
};
