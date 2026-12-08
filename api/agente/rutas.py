"""Endpoint inicial del agente, separado de la API original de CritiqAI."""

import logging
import sqlite3

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from agente.correccion import FalloCorreccion, corregir_borrador
from agente.modelos import RespuestaAtencion, SolicitudAtencion
from agente.orquestador import FalloAgente, OrquestadorAtencion
from api.servicio import ServicioModelo
from api.agente.transmision import transmitir_atencion
from db.atenciones import (CasoNoEncontrado, DecisionInvalida, decidir_caso,
                           guardar_correccion, guardar_error, guardar_resultado,
                           listar_casos, obtener_caso, seleccionar_propuesta, solicitar_correccion)

logger = logging.getLogger("uvicorn.error")


class CorreccionEntrada(BaseModel):
    comentario: str = Field(min_length=5, max_length=1000)


class SeleccionEntrada(BaseModel):
    indice: int = Field(ge=0, le=2)


def crear_router(servicio: ServicioModelo) -> APIRouter:
    router = APIRouter(prefix="/api/agente", tags=["Agente"])

    @router.post("/atenciones", response_model=RespuestaAtencion, summary="Analiza una solicitud de atención")
    def iniciar_atencion(entrada: SolicitudAtencion):
        try:
            resultado = OrquestadorAtencion(servicio).atender(entrada)
            resultado.caso_id = guardar_resultado(entrada, resultado)
            return resultado
        except FalloAgente as exc:
            try:
                guardar_error(exc)
            except sqlite3.Error:
                logger.exception("No se pudo guardar la traza de la solicitud %s", exc.solicitud_id)
            return JSONResponse(
                status_code=exc.estado_http,
                content={"error": str(exc), "codigo": exc.codigo, "solicitud_id": exc.solicitud_id,
                         "traza": [evento.model_dump() for evento in exc.traza]},
            )
        except sqlite3.Error:
            logger.exception("No se pudo registrar la atención")
            raise HTTPException(503, "No se pudo guardar la atención. Intenta de nuevo.") from None

    @router.post("/atenciones/stream", summary="Transmite el avance real de una atención")
    def iniciar_atencion_stream(entrada: SolicitudAtencion):
        return transmitir_atencion(servicio, entrada)

    @router.get("/atenciones", summary="Lista los casos guardados")
    def casos():
        return listar_casos()

    @router.get("/atenciones/{caso_id}", summary="Detalle y versiones de un caso")
    def detalle(caso_id: int):
        try:
            return obtener_caso(caso_id)
        except CasoNoEncontrado:
            raise HTTPException(404, "Caso no encontrado.") from None

    @router.post("/atenciones/{caso_id}/correcciones", summary="Solicita y genera otra versión")
    def corregir(caso_id: int, entrada: CorreccionEntrada):
        try:
            caso = obtener_caso(caso_id)
            if caso["estado"] == "cerrada":
                raise DecisionInvalida("Una atención cerrada no puede corregirse.")
            if caso["estado"] != "correccion_solicitada":
                solicitar_correccion(caso_id, entrada.comentario.strip())
            borrador = corregir_borrador(caso, entrada.comentario.strip())
            guardar_correccion(caso_id, borrador, entrada.comentario.strip())
            return obtener_caso(caso_id)
        except CasoNoEncontrado:
            raise HTTPException(404, "Caso no encontrado.") from None
        except DecisionInvalida as exc:
            raise HTTPException(409, str(exc)) from None
        except FalloCorreccion as exc:
            raise HTTPException(503, str(exc)) from None

    @router.post("/atenciones/{caso_id}/seleccionar", summary="Selecciona una respuesta propuesta")
    def seleccionar(caso_id: int, entrada: SeleccionEntrada):
        try:
            seleccionar_propuesta(caso_id, entrada.indice)
            return obtener_caso(caso_id)
        except CasoNoEncontrado:
            raise HTTPException(404, "Caso no encontrado.") from None
        except DecisionInvalida as exc:
            raise HTTPException(409, str(exc)) from None

    @router.post("/atenciones/{caso_id}/aprobar", summary="Aprueba el borrador para uso manual")
    def aprobar(caso_id: int):
        try:
            decidir_caso(caso_id, "aprobar")
            return obtener_caso(caso_id)
        except CasoNoEncontrado:
            raise HTTPException(404, "Caso no encontrado.") from None
        except DecisionInvalida as exc:
            raise HTTPException(409, str(exc)) from None

    @router.post("/atenciones/{caso_id}/cerrar", summary="Cierra una atención aprobada")
    def cerrar(caso_id: int):
        try:
            decidir_caso(caso_id, "cerrar")
            return obtener_caso(caso_id)
        except CasoNoEncontrado:
            raise HTTPException(404, "Caso no encontrado.") from None
        except DecisionInvalida as exc:
            raise HTTPException(409, str(exc)) from None

    return router
