"""Eventos SSE del agente mientras Groq, CritiqAI y SQLite completan el flujo."""

import json
import logging
import sqlite3
from queue import Queue
from threading import Thread

from fastapi.responses import StreamingResponse

from agente.orquestador import FalloAgente, OrquestadorAtencion
from db.atenciones import guardar_error, guardar_resultado

logger = logging.getLogger("uvicorn.error")


def transmitir_atencion(servicio, entrada):
    cola = Queue()

    def publicar(tipo, **datos):
        cola.put({"tipo": tipo, **datos})

    def ejecutar():
        try:
            resultado = OrquestadorAtencion(
                servicio, on_evento=lambda evento: publicar("paso", evento=evento.model_dump())
            ).atender(entrada)
            resultado.caso_id = guardar_resultado(entrada, resultado)
            if resultado.caso_id is not None:
                publicar("paso", evento={"paso": "caso_guardado", "datos": {"caso_id": resultado.caso_id}})
            publicar("resultado", resultado=resultado.model_dump(mode="json"))
        except FalloAgente as exc:
            try:
                guardar_error(exc)
            except sqlite3.Error:
                logger.exception("No se pudo guardar la traza de %s", exc.solicitud_id)
            publicar("error", error=str(exc), codigo=exc.codigo, solicitud_id=exc.solicitud_id)
        except sqlite3.Error:
            logger.exception("No se pudo registrar la atención transmitida")
            publicar("error", error="No se pudo guardar la atención. Intenta de nuevo.", codigo="guardado_fallido")
        except Exception:
            logger.exception("Fallo inesperado en la atención transmitida")
            publicar("error", error="No se pudo completar la atención. Intenta de nuevo.", codigo="error_interno")
        finally:
            cola.put(None)

    def eventos():
        Thread(target=ejecutar, daemon=True).start()
        while True:
            mensaje = cola.get()
            if mensaje is None:
                break
            yield f"event: {mensaje['tipo']}\ndata: {json.dumps(mensaje, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        eventos(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
