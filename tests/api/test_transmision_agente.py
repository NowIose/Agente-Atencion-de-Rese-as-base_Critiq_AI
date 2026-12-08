"""Comprueba el contrato de eventos sin depender de la red de Groq."""

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agente.modelos import EventoTraza, RespuestaAtencion
from agente.orquestador import FalloAgente
from api.agente import transmision
from api.agente.rutas import crear_router


def test_transmision_emite_pasos_y_resultado_en_orden(monkeypatch):
    class OrquestadorFalso:
        def __init__(self, servicio, on_evento):
            self.on_evento = on_evento

        def atender(self, entrada):
            self.on_evento(EventoTraza(paso="analisis_iniciado"))
            self.on_evento(EventoTraza(paso="ruta", datos={"tipo": "pedir_informacion"}))
            return RespuestaAtencion(
                tipo="pedir_informacion", ruta="pedir_informacion", mensaje="Envía la reseña.", solicitud_id="prueba",
            )

    monkeypatch.setattr(transmision, "OrquestadorAtencion", OrquestadorFalso)
    monkeypatch.setattr(transmision, "guardar_resultado", lambda entrada, resultado: None)
    app = FastAPI()
    app.include_router(crear_router(object()))
    with TestClient(app) as cliente:
        respuesta = cliente.post("/api/agente/atenciones/stream", json={"solicitud": "Necesito ayuda"})
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"].startswith("text/event-stream")
    mensajes = [json.loads(line.removeprefix("data: ")) for line in respuesta.text.splitlines() if line.startswith("data: ")]
    assert [mensaje["tipo"] for mensaje in mensajes] == ["paso", "paso", "resultado"]
    assert [mensaje["evento"]["paso"] for mensaje in mensajes[:2]] == ["analisis_iniciado", "ruta"]
    assert mensajes[-1]["resultado"]["tipo"] == "pedir_informacion"


def test_transmision_error_no_publica_resultado(monkeypatch):
    class OrquestadorFalso:
        def __init__(self, servicio, on_evento):
            self.on_evento = on_evento

        def atender(self, entrada):
            evento = EventoTraza(paso="error", datos={"codigo": "modelo_no_disponible"})
            self.on_evento(evento)
            raise FalloAgente("modelo_no_disponible", "CritiqAI no está disponible.", 503, [evento], "prueba")

    monkeypatch.setattr(transmision, "OrquestadorAtencion", OrquestadorFalso)
    monkeypatch.setattr(transmision, "guardar_error", lambda error: None)
    app = FastAPI()
    app.include_router(crear_router(object()))
    with TestClient(app) as cliente:
        respuesta = cliente.post("/api/agente/atenciones/stream", json={"solicitud": "Atiende mi queja"})
    mensajes = [json.loads(line.removeprefix("data: ")) for line in respuesta.text.splitlines() if line.startswith("data: ")]
    assert [mensaje["tipo"] for mensaje in mensajes] == ["paso", "error"]
    assert mensajes[-1]["codigo"] == "modelo_no_disponible"


def test_caso_guardado_se_confirma_antes_del_resultado(monkeypatch):
    class OrquestadorFalso:
        def __init__(self, servicio, on_evento):
            self.on_evento = on_evento

        def atender(self, entrada):
            self.on_evento(EventoTraza(paso="propuesta_generada", datos={"opciones": 3}))
            return RespuestaAtencion(
                tipo="queja_detectada", ruta="queja_detectada", mensaje="Se prepararon propuestas.", solicitud_id="prueba",
            )

    monkeypatch.setattr(transmision, "OrquestadorAtencion", OrquestadorFalso)
    monkeypatch.setattr(transmision, "guardar_resultado", lambda entrada, resultado: 42)
    app = FastAPI()
    app.include_router(crear_router(object()))
    with TestClient(app) as cliente:
        respuesta = cliente.post("/api/agente/atenciones/stream", json={"solicitud": "Atiende la queja"})
    mensajes = [json.loads(line.removeprefix("data: ")) for line in respuesta.text.splitlines() if line.startswith("data: ")]
    assert [mensaje["tipo"] for mensaje in mensajes] == ["paso", "paso", "resultado"]
    assert mensajes[-2]["evento"] == {"paso": "caso_guardado", "datos": {"caso_id": 42}}
    assert mensajes[-1]["resultado"]["caso_id"] == 42
