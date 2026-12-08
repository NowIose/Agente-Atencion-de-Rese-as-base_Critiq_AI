"""Prueba manual de rutas alternativas con Groq real; requiere .env."""

from fastapi.testclient import TestClient

from api.main import app


ESCENARIOS = [
    ("información faltante", {
        "solicitud": "Ayúdame a responder una queja, pero todavía no tengo el texto del cliente."
    }, "pedir_informacion"),
    ("fuera de alcance", {
        "solicitud": "Calcula el resultado de 2 + 2 y escribe una receta de cocina."
    }, "fuera_de_alcance"),
    ("reseña sin queja", {
        "solicitud": "Revisa esta reseña e indica si hay una queja por atender.",
        "resena": "Excelente producto, llegó a tiempo y funciona perfectamente. Estoy muy satisfecho con la compra."
    }, "sin_queja"),
]


def main():
    with TestClient(app) as cliente:
        for nombre, entrada, esperado in ESCENARIOS:
            respuesta = cliente.post("/api/agente/atenciones", json=entrada)
            datos = respuesta.json()
            tipo = datos.get("tipo", datos.get("codigo", "error"))
            print(f"{nombre}: HTTP {respuesta.status_code}, ruta={tipo}")
            if respuesta.status_code != 200 or tipo != esperado:
                raise RuntimeError(f"Se esperaba {esperado}: {datos.get('error', datos.get('mensaje', 'sin detalle'))}")
            if datos.get("caso_id"):
                raise RuntimeError("La ruta alternativa creó un caso inesperado.")
        print("Las tres rutas alternativas respondieron correctamente.")


if __name__ == "__main__":
    main()
