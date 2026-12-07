"""Adaptador del clasificador existente para Tool use con Groq.

Groq recibe solo el contrato. El backend valida y ejecuta esta función; el LLM
nunca accede directamente al modelo, al sistema de archivos ni a la base de datos.
"""

from typing import Any

from pydantic import ValidationError

from api.esquemas import MAX_CARACTERES, EntradaTexto, Prediccion
from api.servicio import ServicioModelo, TextoSinContenido


class ErrorEntradaHerramienta(ValueError):
    """La reseña solicitada para clasificación no cumple el contrato."""


class ModeloNoDisponible(RuntimeError):
    """El pipeline entrenado no está cargado."""


class ResenaNoAnalizable(ValueError):
    """La reseña no contiene palabras que el pipeline pueda analizar."""


def contrato_clasificar_resena() -> dict[str, Any]:
    """Esquema que se envía a Groq para ofrecer la herramienta."""
    return {
        "type": "function",
        "function": {
            "name": "clasificar_resena",
            "description": (
                "Clasifica una reseña de producto en español con el modelo real de "
                "CritiqAI. Úsala para solicitudes dentro del alcance antes de "
                "proponer una atención. Devuelve sentimiento, confianza, "
                "probabilidades y términos clave; no determina por sí sola "
                "si existe una queja concreta."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "texto": {
                        "type": "string",
                        "description": "Texto original de la reseña, sin modificar.",
                        "minLength": 1,
                        "maxLength": MAX_CARACTERES,
                    }
                },
                "required": ["texto"],
                "additionalProperties": False,
            },
        },
    }


def clasificar_resena(texto: str, servicio: ServicioModelo) -> dict[str, Any]:
    """Valida la reseña y usa exactamente el pipeline cargado por CritiqAI."""
    try:
        entrada = EntradaTexto.model_validate({"texto": texto})
    except ValidationError as exc:
        raise ErrorEntradaHerramienta(
            f"La reseña debe ser texto no vacío de hasta {MAX_CARACTERES} caracteres."
        ) from exc

    if not servicio.listo:
        raise ModeloNoDisponible(servicio.error_carga or "El modelo de CritiqAI no está cargado.")

    try:
        resultado = servicio.predecir(entrada.texto)
    except TextoSinContenido as exc:
        raise ResenaNoAnalizable(str(exc)) from exc

    return Prediccion.model_validate(resultado).model_dump(exclude={"id"})
