"""Evita que una variable de sesión vacía o de ejemplo oculte .env."""

import pytest

import agente.config as config


@pytest.mark.parametrize("valor_sesion", ["", "PEGA_AQUI_TU_CLAVE"])
def test_clave_valida_en_env_prevalece_sobre_sesion_incompleta(monkeypatch, tmp_path, valor_sesion):
    archivo = tmp_path / ".env"
    archivo.write_text("GROQ_API_KEY=gsk_clave_de_prueba\n", encoding="utf-8")
    monkeypatch.setattr(config, "RUTA_ENV", archivo)
    monkeypatch.setenv("GROQ_API_KEY", valor_sesion)

    resultado = config.ConfiguracionGroq.desde_entorno()

    assert resultado.api_key == "gsk_clave_de_prueba"


def test_clave_valida_de_sesion_tiene_prioridad(monkeypatch, tmp_path):
    archivo = tmp_path / ".env"
    archivo.write_text("GROQ_API_KEY=gsk_clave_de_archivo\n", encoding="utf-8")
    monkeypatch.setattr(config, "RUTA_ENV", archivo)
    monkeypatch.setenv("GROQ_API_KEY", "gsk_clave_de_sesion")

    assert config.ConfiguracionGroq.desde_entorno().api_key == "gsk_clave_de_sesion"
