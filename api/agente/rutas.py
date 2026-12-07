"""Endpoint inicial del agente, separado de la API original de CritiqAI."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from agente.modelos import RespuestaAtencion, SolicitudAtencion
from agente.orquestador import FalloAgente, OrquestadorAtencion
from api.servicio import ServicioModelo


def crear_router(servicio: ServicioModelo) -> APIRouter:
    router = APIRouter(prefix="/api/agente", tags=["Agente"])

    @router.post("/atenciones", response_model=RespuestaAtencion, summary="Analiza una solicitud de atención")
    def iniciar_atencion(entrada: SolicitudAtencion):
        try:
            return OrquestadorAtencion(servicio).atender(entrada)
        except FalloAgente as exc:
            return JSONResponse(
                status_code=exc.estado_http,
                content={"error": str(exc), "codigo": exc.codigo, "solicitud_id": exc.solicitud_id,
                         "traza": [evento.model_dump() for evento in exc.traza]},
            )

    return router
