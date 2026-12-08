"""Contratos de entrada y salida del flujo inicial del agente."""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from api.esquemas import MAX_CARACTERES, Prediccion


class SolicitudAtencion(BaseModel):
    solicitud: str = Field(min_length=1, max_length=1000)
    resena: str | None = Field(default=None, max_length=MAX_CARACTERES)
    producto: str | None = Field(default=None, max_length=200)
    tipo_producto: str | None = Field(default=None, max_length=100)
    soluciones_autorizadas: list[str] = Field(default_factory=list, max_length=5)

    @field_validator("solicitud", "resena", "producto", "tipo_producto")
    @classmethod
    def quitar_espacios(cls, valor: str | None) -> str | None:
        return valor.strip() if valor is not None else None

    @field_validator("solicitud")
    @classmethod
    def solicitud_no_vacia(cls, valor: str) -> str:
        if not valor:
            raise ValueError("Describe qué necesitas hacer con la reseña.")
        return valor

    @field_validator("soluciones_autorizadas")
    @classmethod
    def validar_soluciones(cls, valores: list[str]) -> list[str]:
        if any(not valor.strip() or len(valor) > 200 for valor in valores):
            raise ValueError("Cada solución autorizada debe tener entre 1 y 200 caracteres.")
        return [valor.strip() for valor in valores]


class EventoTraza(BaseModel):
    paso: str
    datos: dict[str, Any] = Field(default_factory=dict)


class PropuestaBorrador(BaseModel):
    titulo: str = Field(min_length=1, max_length=80)
    enfoque: str = Field(min_length=1, max_length=200)
    borrador: str = Field(min_length=1, max_length=2500)
    hecho_resena: str | None = Field(default=None, max_length=300)
    solucion_autorizada: str | None = Field(default=None, max_length=200)

    @field_validator("titulo", "enfoque", "borrador")
    @classmethod
    def sin_espacios_vacios(cls, valor: str) -> str:
        valor = valor.strip()
        if not valor:
            raise ValueError("La propuesta no puede estar vacía.")
        return valor

    @field_validator("hecho_resena", "solucion_autorizada")
    @classmethod
    def limpiar_contexto(cls, valor: str | None) -> str | None:
        return valor.strip() if valor is not None else None


class RespuestaAtencion(BaseModel):
    tipo: Literal["pedir_informacion", "fuera_de_alcance", "sin_queja", "queja_detectada"]
    ruta: str
    mensaje: str
    solicitud_id: str
    prediccion: Prediccion | None = None
    problema: str | None = None
    evidencia: str | None = None
    accion_sugerida: str | None = None
    borrador: str | None = None
    propuestas: list[PropuestaBorrador] = Field(default_factory=list)
    revision: Literal["pendiente_seleccion", "pendiente_revision"] | None = None
    caso_id: int | None = None
    traza: list[EventoTraza] = Field(default_factory=list)
