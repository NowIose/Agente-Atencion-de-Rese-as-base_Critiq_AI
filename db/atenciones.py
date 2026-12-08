"""Persistencia independiente de casos, versiones y eventos del agente."""

import json
from pathlib import Path

from db.database import obtener_conexion


class CasoNoEncontrado(Exception):
    pass


class DecisionInvalida(Exception):
    pass


def inicializar_atenciones(ruta_db: Path | None = None) -> None:
    with obtener_conexion(ruta_db) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS casos_atencion (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                solicitud_id TEXT NOT NULL UNIQUE,
                solicitud TEXT NOT NULL,
                resena TEXT NOT NULL,
                producto TEXT,
                tipo_producto TEXT,
                soluciones_autorizadas TEXT NOT NULL,
                propuestas TEXT NOT NULL DEFAULT '[]',
                opcion_elegida INTEGER,
                ruta TEXT NOT NULL,
                problema TEXT NOT NULL,
                evidencia TEXT NOT NULL,
                accion_sugerida TEXT NOT NULL,
                sentimiento TEXT NOT NULL,
                confianza REAL NOT NULL,
                estado TEXT NOT NULL DEFAULT 'pendiente_revision',
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                cerrado_en TEXT
            );
            CREATE TABLE IF NOT EXISTS borradores_atencion (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                caso_id INTEGER NOT NULL REFERENCES casos_atencion(id),
                version INTEGER NOT NULL,
                texto TEXT NOT NULL,
                comentario TEXT,
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(caso_id, version)
            );
            CREATE TABLE IF NOT EXISTS eventos_atencion (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                caso_id INTEGER REFERENCES casos_atencion(id),
                solicitud_id TEXT NOT NULL,
                paso TEXT NOT NULL,
                datos TEXT NOT NULL,
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """)
        columnas = {fila["name"] for fila in conn.execute("PRAGMA table_info(casos_atencion)")}
        for nombre, definicion in (
            ("tipo_producto", "TEXT"),
            ("propuestas", "TEXT NOT NULL DEFAULT '[]'"),
            ("opcion_elegida", "INTEGER"),
        ):
            if nombre not in columnas:
                conn.execute(f"ALTER TABLE casos_atencion ADD COLUMN {nombre} {definicion}")


def guardar_resultado(entrada, respuesta, ruta_db: Path | None = None):
    """Guarda el caso y toda su traza en una transacción; devuelve el ID o None."""
    with obtener_conexion(ruta_db) as conn:
        caso_id = None
        if respuesta.tipo == "queja_detectada":
            if not respuesta.prediccion or not respuesta.borrador or not entrada.resena:
                raise ValueError("La propuesta no contiene datos suficientes para crear el caso.")
            propuestas = [opcion.model_dump() for opcion in respuesta.propuestas]
            estado = "pendiente_seleccion" if propuestas else "pendiente_revision"
            cursor = conn.execute("""
                INSERT INTO casos_atencion
                (solicitud_id, solicitud, resena, producto, tipo_producto,
                 soluciones_autorizadas, propuestas, estado, ruta, problema,
                 evidencia, accion_sugerida, sentimiento, confianza)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (respuesta.solicitud_id, entrada.solicitud, entrada.resena, entrada.producto,
                  entrada.tipo_producto, json.dumps(entrada.soluciones_autorizadas, ensure_ascii=False),
                  json.dumps(propuestas, ensure_ascii=False), estado, respuesta.ruta,
                  respuesta.problema, respuesta.evidencia, respuesta.accion_sugerida,
                  respuesta.prediccion.sentimiento, respuesta.prediccion.confianza))
            caso_id = cursor.lastrowid
            if not propuestas:
                conn.execute("INSERT INTO borradores_atencion (caso_id, version, texto) VALUES (?, 1, ?)",
                             (caso_id, respuesta.borrador))
        for evento in respuesta.traza:
            conn.execute("INSERT INTO eventos_atencion (caso_id, solicitud_id, paso, datos) VALUES (?, ?, ?, ?)",
                         (caso_id, respuesta.solicitud_id, evento.paso,
                          json.dumps(evento.datos, ensure_ascii=False)))
        if caso_id is not None:
            conn.execute("INSERT INTO eventos_atencion (caso_id, solicitud_id, paso, datos) VALUES (?, ?, 'caso_guardado', ?)",
                         (caso_id, respuesta.solicitud_id, json.dumps({"caso_id": caso_id})))
    return caso_id


def guardar_error(error, ruta_db: Path | None = None):
    with obtener_conexion(ruta_db) as conn:
        for evento in error.traza:
            conn.execute("INSERT INTO eventos_atencion (caso_id, solicitud_id, paso, datos) VALUES (NULL, ?, ?, ?)",
                         (error.solicitud_id, evento.paso, json.dumps(evento.datos, ensure_ascii=False)))


def listar_casos(ruta_db: Path | None = None):
    with obtener_conexion(ruta_db) as conn:
        return [dict(row) for row in conn.execute("""
            SELECT id, producto, problema, sentimiento, confianza, estado, creado_en, cerrado_en
            FROM casos_atencion ORDER BY id DESC
        """)]


def obtener_caso(caso_id: int, ruta_db: Path | None = None):
    with obtener_conexion(ruta_db) as conn:
        fila = conn.execute("SELECT * FROM casos_atencion WHERE id = ?", (caso_id,)).fetchone()
        if not fila:
            raise CasoNoEncontrado()
        caso = dict(fila)
        caso["soluciones_autorizadas"] = json.loads(caso["soluciones_autorizadas"])
        caso["propuestas"] = json.loads(caso["propuestas"])
        caso["borradores"] = [dict(r) for r in conn.execute(
            "SELECT id, version, texto, comentario, creado_en FROM borradores_atencion WHERE caso_id = ? ORDER BY version DESC", (caso_id,))]
        caso["borrador"] = caso["borradores"][0]["texto"] if caso["borradores"] else None
        caso["eventos"] = [{**dict(r), "datos": json.loads(r["datos"])} for r in conn.execute(
            "SELECT paso, datos, creado_en FROM eventos_atencion WHERE caso_id = ? ORDER BY id", (caso_id,))]
        return caso


def seleccionar_propuesta(caso_id: int, indice: int, ruta_db: Path | None = None):
    with obtener_conexion(ruta_db) as conn:
        fila = conn.execute("SELECT estado, solicitud_id, propuestas FROM casos_atencion WHERE id = ?", (caso_id,)).fetchone()
        if not fila:
            raise CasoNoEncontrado()
        if fila["estado"] != "pendiente_seleccion":
            raise DecisionInvalida("Este caso no está esperando una selección de respuesta.")
        propuestas = json.loads(fila["propuestas"])
        if indice < 0 or indice >= len(propuestas):
            raise DecisionInvalida("La propuesta seleccionada no existe.")
        opcion = propuestas[indice]
        conn.execute("INSERT INTO borradores_atencion (caso_id, version, texto) VALUES (?, 1, ?)",
                     (caso_id, opcion["borrador"]))
        conn.execute("UPDATE casos_atencion SET estado = 'pendiente_revision', opcion_elegida = ? WHERE id = ?",
                     (indice, caso_id))
        conn.execute("INSERT INTO eventos_atencion (caso_id, solicitud_id, paso, datos) VALUES (?, ?, 'propuesta_seleccionada', ?)",
                     (caso_id, fila["solicitud_id"], json.dumps({"numero": indice + 1, "titulo": opcion["titulo"]}, ensure_ascii=False)))


def solicitar_correccion(caso_id: int, comentario: str, ruta_db: Path | None = None):
    with obtener_conexion(ruta_db) as conn:
        fila = conn.execute("SELECT estado, solicitud_id FROM casos_atencion WHERE id = ?", (caso_id,)).fetchone()
        if not fila:
            raise CasoNoEncontrado()
        if fila["estado"] == "cerrada":
            raise DecisionInvalida("Una atención cerrada no puede corregirse.")
        conn.execute("UPDATE casos_atencion SET estado = 'correccion_solicitada' WHERE id = ?", (caso_id,))
        conn.execute("INSERT INTO eventos_atencion (caso_id, solicitud_id, paso, datos) VALUES (?, ?, 'correccion_solicitada', ?)",
                     (caso_id, fila["solicitud_id"], json.dumps({"comentario": comentario}, ensure_ascii=False)))


def guardar_correccion(caso_id: int, texto: str, comentario: str, ruta_db: Path | None = None):
    with obtener_conexion(ruta_db) as conn:
        fila = conn.execute("SELECT estado, solicitud_id FROM casos_atencion WHERE id = ?", (caso_id,)).fetchone()
        if not fila:
            raise CasoNoEncontrado()
        if fila["estado"] != "correccion_solicitada":
            raise DecisionInvalida("El caso no está esperando una corrección.")
        version = conn.execute("SELECT MAX(version) FROM borradores_atencion WHERE caso_id = ?", (caso_id,)).fetchone()[0] + 1
        conn.execute("INSERT INTO borradores_atencion (caso_id, version, texto, comentario) VALUES (?, ?, ?, ?)",
                     (caso_id, version, texto, comentario))
        conn.execute("UPDATE casos_atencion SET estado = 'pendiente_revision' WHERE id = ?", (caso_id,))
        conn.execute("INSERT INTO eventos_atencion (caso_id, solicitud_id, paso, datos) VALUES (?, ?, 'borrador_corregido', ?)",
                     (caso_id, fila["solicitud_id"], json.dumps({"version": version}, ensure_ascii=False)))


def decidir_caso(caso_id: int, decision: str, ruta_db: Path | None = None):
    with obtener_conexion(ruta_db) as conn:
        fila = conn.execute("SELECT estado, solicitud_id FROM casos_atencion WHERE id = ?", (caso_id,)).fetchone()
        if not fila:
            raise CasoNoEncontrado()
        estado = fila["estado"]
        if decision == "aprobar" and estado == "pendiente_revision":
            nuevo = "borrador_aprobado"
        elif decision == "cerrar" and estado == "borrador_aprobado":
            nuevo = "cerrada"
        else:
            raise DecisionInvalida("La decisión no corresponde al estado actual del caso.")
        conn.execute("UPDATE casos_atencion SET estado = ?, cerrado_en = CASE WHEN ? = 'cerrada' THEN CURRENT_TIMESTAMP ELSE cerrado_en END WHERE id = ?",
                     (nuevo, nuevo, caso_id))
        conn.execute("INSERT INTO eventos_atencion (caso_id, solicitud_id, paso, datos) VALUES (?, ?, ?, '{}')",
                     (caso_id, fila["solicitud_id"], nuevo))
