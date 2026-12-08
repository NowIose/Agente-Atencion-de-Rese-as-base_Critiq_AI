"""Comprueba eventos SSE con Uvicorn y Groq reales, sin crear un caso."""

import json
import socket
import time
from threading import Thread

import httpx
import uvicorn

from api.main import app


def puerto_libre():
    with socket.socket() as conexion:
        conexion.bind(("127.0.0.1", 0))
        return conexion.getsockname()[1]


def main():
    puerto = puerto_libre()
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="error"))
    hilo = Thread(target=servidor.run, daemon=True)
    hilo.start()
    base = f"http://127.0.0.1:{puerto}"
    try:
        with httpx.Client(timeout=45) as cliente:
            for _ in range(100):
                try:
                    if cliente.get(f"{base}/api/health").status_code == 200:
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(.1)
            else:
                raise RuntimeError("El servidor de prueba no inició.")

            inicio = time.monotonic()
            eventos = []
            with cliente.stream("POST", f"{base}/api/agente/atenciones/stream", json={
                "solicitud": "Indica si esta reseña contiene una queja por atender.",
                "resena": "Excelente producto, llegó a tiempo y funciona perfectamente. Estoy satisfecho con la compra.",
            }) as respuesta:
                assert respuesta.status_code == 200
                assert respuesta.headers["content-type"].startswith("text/event-stream")
                for linea in respuesta.iter_lines():
                    if not linea.startswith("data: "):
                        continue
                    mensaje = json.loads(linea[6:])
                    nombre = mensaje["evento"]["paso"] if mensaje["tipo"] == "paso" else mensaje["tipo"]
                    eventos.append(nombre)
                    print(f"{time.monotonic() - inicio:.2f}s: {nombre}")
                    if mensaje["tipo"] == "error":
                        raise RuntimeError(mensaje["error"])
                    if mensaje["tipo"] == "resultado" and mensaje["resultado"]["tipo"] != "sin_queja":
                        raise RuntimeError("La reseña positiva produjo una ruta inesperada.")
            requeridos = ["analisis_iniciado", "ruta", "herramienta_solicitada",
                          "herramienta_resultado", "redaccion_iniciada", "ruta_final", "resultado"]
            if any(nombre not in eventos for nombre in requeridos) or eventos[-1] != "resultado":
                raise RuntimeError(f"Secuencia de eventos incompleta: {eventos}")
            print("La transmisión entregó pasos reales antes del resultado final.")
    finally:
        servidor.should_exit = True
        hilo.join(timeout=10)


if __name__ == "__main__":
    main()
