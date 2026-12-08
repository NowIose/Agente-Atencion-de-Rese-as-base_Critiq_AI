"""Configuración del proveedor LLM del agente."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values, load_dotenv


MODELO_GROQ_PREDETERMINADO = "openai/gpt-oss-120b"
RUTA_ENV = Path(__file__).resolve().parents[1] / ".env"


class ConfiguracionGroqIncompleta(RuntimeError):
    """Falta la configuración necesaria para llamar a Groq."""


@dataclass(frozen=True)
class ConfiguracionGroq:
    api_key: str
    modelo: str

    @classmethod
    def desde_entorno(cls) -> "ConfiguracionGroq":
        load_dotenv(RUTA_ENV, override=False)
        clave = os.getenv("GROQ_API_KEY", "").strip()
        if not clave or clave == "PEGA_AQUI_TU_CLAVE":
            # Una variable vacía o de ejemplo no debe ocultar una clave válida en .env.
            clave = (dotenv_values(RUTA_ENV).get("GROQ_API_KEY") or "").strip()
        if not clave or clave == "PEGA_AQUI_TU_CLAVE":
            raise ConfiguracionGroqIncompleta(
                "Falta GROQ_API_KEY. Configúrala en el entorno del backend."
            )
        modelo = os.getenv("GROQ_MODEL", MODELO_GROQ_PREDETERMINADO).strip()
        if not modelo:
            raise ConfiguracionGroqIncompleta("GROQ_MODEL no puede estar vacío.")
        return cls(api_key=clave, modelo=modelo)


def crear_cliente_groq(configuracion: ConfiguracionGroq | None = None):
    """Crea el cliente solo al usar el agente; la API base no requiere clave."""
    config = configuracion or ConfiguracionGroq.desde_entorno()
    from groq import Groq

    return Groq(api_key=config.api_key, timeout=20.0)
