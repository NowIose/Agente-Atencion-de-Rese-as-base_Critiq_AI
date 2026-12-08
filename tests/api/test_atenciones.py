"""Verifica persistencia y transiciones humanas sin llamar a Groq."""

import pytest
import sqlite3

from agente.modelos import EventoTraza, PropuestaBorrador, RespuestaAtencion, SolicitudAtencion
from api.esquemas import Prediccion
from db.atenciones import (DecisionInvalida, decidir_caso, guardar_correccion,
                           guardar_resultado, inicializar_atenciones, listar_casos,
                           obtener_caso, seleccionar_propuesta, solicitar_correccion)


def test_caso_y_revisiones_persisten(tmp_path):
    ruta = tmp_path / "atenciones.db"
    inicializar_atenciones(ruta)
    entrada = SolicitudAtencion(solicitud="Atiende la queja", resena="El producto llegó roto")
    respuesta = RespuestaAtencion(
        tipo="queja_detectada", ruta="queja_detectada", mensaje="Queja detectada",
        solicitud_id="solicitud-1", problema="Producto roto", evidencia="llegó roto",
        accion_sugerida="Revisar el pedido", borrador="Lamentamos el problema.",
        prediccion=Prediccion(texto=entrada.resena, sentimiento="negativo", confianza=.98,
                             probabilidades={"negativo": .98, "positivo": .02},
                             texto_procesado="producto roto"),
        traza=[EventoTraza(paso="herramienta_resultado", datos={"nombre": "clasificar_resena"})],
    )
    caso_id = guardar_resultado(entrada, respuesta, ruta)
    assert len(listar_casos(ruta)) == 1
    assert obtener_caso(caso_id, ruta)["borrador"] == "Lamentamos el problema."
    with pytest.raises(DecisionInvalida):
        decidir_caso(caso_id, "cerrar", ruta)
    solicitar_correccion(caso_id, "Respuesta más breve", ruta)
    guardar_correccion(caso_id, "Lo sentimos. Revisaremos el pedido.", "Respuesta más breve", ruta)
    decidir_caso(caso_id, "aprobar", ruta)
    assert obtener_caso(caso_id, ruta)["estado"] == "borrador_aprobado"
    decidir_caso(caso_id, "cerrar", ruta)
    caso = obtener_caso(caso_id, ruta)
    assert caso["estado"] == "cerrada"
    assert len(caso["borradores"]) == 2
    assert any(evento["paso"] == "herramienta_resultado" for evento in caso["eventos"])


def test_tres_propuestas_exigen_seleccion_antes_de_aprobar(tmp_path):
    ruta = tmp_path / "atenciones.db"
    inicializar_atenciones(ruta)
    entrada = SolicitudAtencion(solicitud="Atiende la queja", resena="El auricular dejó de sonar",
                               producto="Auricular A", tipo_producto="Electrónica")
    opciones = [PropuestaBorrador(titulo=f"Opción {n}", enfoque="Tono diferente",
                                   borrador=f"Borrador {n}") for n in range(1, 4)]
    respuesta = RespuestaAtencion(
        tipo="queja_detectada", ruta="queja_detectada", mensaje="Queja detectada", solicitud_id="solicitud-2",
        problema="Fallo de audio", evidencia="dejó de sonar", accion_sugerida="Revisar producto",
        borrador=opciones[0].borrador, propuestas=opciones,
        prediccion=Prediccion(texto=entrada.resena, sentimiento="negativo", confianza=.9,
                             probabilidades={"negativo": .9, "positivo": .1}, texto_procesado="auricular sonar"),
    )
    caso_id = guardar_resultado(entrada, respuesta, ruta)
    caso = obtener_caso(caso_id, ruta)
    assert caso["estado"] == "pendiente_seleccion"
    assert caso["tipo_producto"] == "Electrónica"
    assert caso["borrador"] is None and len(caso["propuestas"]) == 3
    with pytest.raises(DecisionInvalida):
        decidir_caso(caso_id, "aprobar", ruta)
    with pytest.raises(DecisionInvalida):
        seleccionar_propuesta(caso_id, 5, ruta)
    seleccionar_propuesta(caso_id, 1, ruta)
    caso = obtener_caso(caso_id, ruta)
    assert caso["estado"] == "pendiente_revision"
    assert caso["opcion_elegida"] == 1 and caso["borrador"] == "Borrador 2"
    decidir_caso(caso_id, "aprobar", ruta)
    assert obtener_caso(caso_id, ruta)["estado"] == "borrador_aprobado"


def test_migracion_conserva_caso_anterior(tmp_path):
    ruta = tmp_path / "anterior.db"
    with sqlite3.connect(ruta) as conn:
        conn.execute("""CREATE TABLE casos_atencion (
            id INTEGER PRIMARY KEY, solicitud_id TEXT, solicitud TEXT, resena TEXT,
            producto TEXT, soluciones_autorizadas TEXT, ruta TEXT, problema TEXT,
            evidencia TEXT, accion_sugerida TEXT, sentimiento TEXT, confianza REAL,
            estado TEXT, creado_en TEXT, cerrado_en TEXT
        )""")
        conn.execute("""INSERT INTO casos_atencion VALUES
            (1, 'anterior', 'Atender', 'Llegó roto', 'Producto A', '[]',
             'queja_detectada', 'Daño', 'Llegó roto', 'Revisar', 'negativo', .9,
             'borrador_aprobado', '2026-12-01', NULL)""")
    inicializar_atenciones(ruta)
    with sqlite3.connect(ruta) as conn:
        conn.execute("INSERT INTO borradores_atencion (caso_id, version, texto) VALUES (1, 1, 'Respuesta previa')")
    caso = obtener_caso(1, ruta)
    assert caso["estado"] == "borrador_aprobado"
    assert caso["borrador"] == "Respuesta previa"
    assert caso["propuestas"] == []
    assert caso["tipo_producto"] is None
