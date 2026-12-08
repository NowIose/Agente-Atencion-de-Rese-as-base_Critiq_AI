"""Comprueba con Groq real la base de tres propuestas sin crear casos."""

from agente.modelos import SolicitudAtencion
from agente.orquestador import OrquestadorAtencion
from api.servicio import ServicioModelo


def main():
    servicio = ServicioModelo()
    servicio.cargar()
    if not servicio.listo:
        raise RuntimeError(servicio.error_carga or "No se pudo cargar CritiqAI.")
    entrada = SolicitudAtencion(
        solicitud="Prepara respuestas empáticas a esta queja sin prometer cambios ni devoluciones.",
        resena="Compré unos auriculares y el lado izquierdo dejó de sonar al tercer día. Necesito ayuda para resolverlo.",
        producto="Auriculares de ejemplo", tipo_producto="Auriculares inalámbricos",
        soluciones_autorizadas=["Ofrecer revisión técnica del producto"],
    )
    resultado = OrquestadorAtencion(servicio).atender(entrada)
    assert resultado.tipo == "queja_detectada" and len(resultado.propuestas) == 3
    for indice, opcion in enumerate(resultado.propuestas, 1):
        hecho = " ".join(opcion.hecho_resena.casefold().split())
        assert hecho in " ".join(entrada.resena.casefold().split())
        assert opcion.solucion_autorizada in (None, *entrada.soluciones_autorizadas)
        print(f"Opción {indice}: {opcion.titulo} | dato citado: {opcion.hecho_resena} | solución autorizada: {opcion.solucion_autorizada or 'ninguna'}")
    print("Tres propuestas con contexto verificable. No se creó un caso de prueba.")


if __name__ == "__main__":
    main()
