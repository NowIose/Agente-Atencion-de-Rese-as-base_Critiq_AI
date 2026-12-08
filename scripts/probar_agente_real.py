"""Prueba manual con Groq real; requiere .env y crea un caso de ejemplo en SQLite."""

from fastapi.testclient import TestClient

from api.main import app


def verificar(respuesta, etapa):
    datos = respuesta.json()
    if respuesta.status_code >= 400:
        raise RuntimeError(f"{etapa}: HTTP {respuesta.status_code}: {datos.get('error', datos.get('detalle', 'sin detalle'))}")
    print(f"{etapa}: HTTP {respuesta.status_code}")
    return datos


def main():
    with TestClient(app) as cliente:
        salud = verificar(cliente.get("/api/health"), "Salud")
        if not salud["modelo_cargado"]:
            raise RuntimeError("El modelo entrenado de CritiqAI no está cargado.")

        entrada = {
            "solicitud": "Prepara una respuesta empática a esta queja. Ofrece únicamente revisión técnica.",
            "resena": "Compré unos auriculares y el lado izquierdo dejó de sonar al tercer día. Necesito ayuda para resolverlo.",
            "producto": "Auriculares de ejemplo",
            "tipo_producto": "Auriculares inalámbricos",
            "soluciones_autorizadas": ["Ofrecer revisión técnica del producto"],
        }
        resultado = verificar(cliente.post("/api/agente/atenciones", json=entrada), "Análisis real")
        print("Ruta:", resultado["tipo"])
        if resultado["tipo"] != "queja_detectada":
            raise RuntimeError("La queja concreta no produjo un caso.")
        if not resultado.get("caso_id") or not resultado.get("prediccion"):
            raise RuntimeError("Falta el ID persistido o la predicción de CritiqAI.")
        caso_id = resultado["caso_id"]
        print("Caso:", caso_id, "| sentimiento:", resultado["prediccion"]["sentimiento"])
        assert len(resultado["propuestas"]) == 3
        caso = verificar(cliente.get(f"/api/agente/atenciones/{caso_id}"), "Recuperación del caso")
        assert caso["estado"] == "pendiente_seleccion"
        assert len(caso["borradores"]) == 0
        assert any(e["paso"] == "herramienta_resultado" for e in caso["eventos"])

        caso = verificar(cliente.post(f"/api/agente/atenciones/{caso_id}/seleccionar", json={"indice": 1}),
                        "Selección de respuesta")
        assert caso["estado"] == "pendiente_revision"
        assert caso["borrador"] == resultado["propuestas"][1]["borrador"]

        verificar(cliente.post(f"/api/agente/atenciones/{caso_id}/correcciones",
                                json={"comentario": "Haz la respuesta más breve y mantén únicamente la revisión técnica."}),
                 "Corrección con Groq")
        caso = verificar(cliente.get(f"/api/agente/atenciones/{caso_id}"), "Versión corregida")
        assert caso["estado"] == "pendiente_revision" and len(caso["borradores"]) == 2
        caso = verificar(cliente.post(f"/api/agente/atenciones/{caso_id}/aprobar"), "Aprobación")
        assert caso["estado"] == "borrador_aprobado"
        caso = verificar(cliente.post(f"/api/agente/atenciones/{caso_id}/cerrar"), "Cierre")
        assert caso["estado"] == "cerrada"
        assert any(c["id"] == caso_id for c in verificar(cliente.get("/api/agente/atenciones"), "Listado"))
        print("Flujo completo confirmado. No se envió ninguna respuesta al cliente.")


if __name__ == "__main__":
    main()
