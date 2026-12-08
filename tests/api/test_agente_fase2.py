"""Comprueba las decisiones y el límite de herramientas sin llamar a Groq."""

import json
from types import SimpleNamespace

import pytest

from agente.config import ConfiguracionGroq
from agente.modelos import SolicitudAtencion
from agente.orquestador import FalloAgente, OrquestadorAtencion


class ClienteGuion:
    def __init__(self, mensajes):
        self.respuestas = list(mensajes)
        self.llamadas = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.completar))

    def completar(self, **argumentos):
        self.llamadas.append(argumentos)
        return SimpleNamespace(choices=[SimpleNamespace(message=self.respuestas.pop(0))])


class ServicioGuion:
    listo = True
    error_carga = None

    def __init__(self):
        self.textos = []

    def predecir(self, texto):
        self.textos.append(texto)
        return {
            "texto": texto,
            "sentimiento": "negativo",
            "confianza": 0.98,
            "probabilidades": {"negativo": 0.98, "positivo": 0.02},
            "texto_procesado": "producto roto",
            "terminos_clave": [],
        }


CONFIG = ConfiguracionGroq(api_key="solo_para_prueba", modelo="modelo_prueba")


def respuesta(contenido=None, llamadas=None):
    return SimpleNamespace(content=contenido, tool_calls=llamadas)


def llamada(texto, id="tool-1"):
    return SimpleNamespace(id=id, function=SimpleNamespace(
        name="clasificar_resena", arguments=json.dumps({"texto": texto})
    ))


def test_queja_usa_prediccion_real_y_dos_llamadas():
    texto = "El producto llegó roto"
    cliente = ClienteGuion([
        respuesta(llamadas=[llamada(texto)]),
        respuesta(json.dumps({
            "tipo": "queja_detectada", "mensaje": "Queja por daño",
            "problema": "Producto roto", "evidencia": "llegó roto",
            "accion_sugerida": "Verificar el pedido",
            "propuestas": [
                {"titulo": "Breve", "enfoque": "Respuesta directa", "hecho_resena": "llegó roto", "solucion_autorizada": None, "borrador": "Lamentamos el daño. Revisaremos el caso."},
                {"titulo": "Empática", "enfoque": "Reconocer la molestia", "hecho_resena": "El producto llegó roto", "solucion_autorizada": None, "borrador": "Sentimos que el producto llegara dañado. Revisaremos el caso."},
                {"titulo": "Detallada", "enfoque": "Pedir información", "hecho_resena": "llegó roto", "solucion_autorizada": None, "borrador": "Lamentamos que llegara dañado. Compártenos el número de pedido para revisarlo."},
            ],
        })),
    ])
    servicio = ServicioGuion()
    resultado = OrquestadorAtencion(servicio, cliente, CONFIG).atender(
        SolicitudAtencion(solicitud="Atiende esta queja", resena=texto)
    )

    assert resultado.tipo == "queja_detectada"
    assert resultado.prediccion.sentimiento == "negativo"
    assert resultado.caso_id is None  # Persistencia: fase 4.
    assert resultado.revision == "pendiente_seleccion"
    assert len(resultado.propuestas) == 3
    assert resultado.propuestas[0].hecho_resena == "llegó roto"
    assert servicio.textos == [texto]
    assert len(cliente.llamadas) == 2
    assert any(evento.paso == "herramienta_resultado" for evento in resultado.traza)


def test_solicitud_incompleta_no_ejecuta_clasificador():
    cliente = ClienteGuion([respuesta('{"tipo":"pedir_informacion","mensaje":"¿Cuál es la reseña?"}')])
    servicio = ServicioGuion()
    resultado = OrquestadorAtencion(servicio, cliente, CONFIG).atender(
        SolicitudAtencion(solicitud="Ayúdame con una queja")
    )
    assert resultado.tipo == "pedir_informacion"
    assert servicio.textos == []
    assert len(cliente.llamadas) == 1


def test_rechaza_una_segunda_herramienta():
    texto = "El producto llegó roto"
    cliente = ClienteGuion([respuesta(llamadas=[llamada(texto), llamada(texto, "tool-2")])])
    servicio = ServicioGuion()
    with pytest.raises(FalloAgente) as error:
        OrquestadorAtencion(servicio, cliente, CONFIG).atender(
            SolicitudAtencion(solicitud="Atiende esta queja", resena=texto)
        )
    assert error.value.codigo == "limite_herramientas"
    assert servicio.textos == []


def test_fallo_del_clasificador_no_inventa_prediccion():
    texto = "El producto llegó roto"
    cliente = ClienteGuion([respuesta(llamadas=[llamada(texto)])])
    servicio = ServicioGuion()
    servicio.listo = False
    servicio.error_carga = "Modelo ausente"
    with pytest.raises(FalloAgente) as error:
        OrquestadorAtencion(servicio, cliente, CONFIG).atender(
            SolicitudAtencion(solicitud="Atiende esta queja", resena=texto)
        )
    assert error.value.codigo == "modelo_no_disponible"
    assert error.value.estado_http == 503
    assert servicio.textos == []
    assert len(cliente.llamadas) == 1


@pytest.mark.parametrize("hecho,solucion", [
    ("El pedido llegó tarde", None),
    ("llegó roto", "Reembolso sin condiciones"),
])
def test_rechaza_fundamento_no_verificable(hecho, solucion):
    texto = "El producto llegó roto"
    decision = {
        "tipo": "queja_detectada", "mensaje": "Queja por daño", "problema": "Producto roto",
        "evidencia": "llegó roto", "accion_sugerida": "Revisar el pedido",
        "propuestas": [
            {"titulo": f"Opción {n}", "enfoque": "Respuesta prudente", "hecho_resena": hecho,
             "solucion_autorizada": solucion, "borrador": f"Respuesta {n} al cliente."}
            for n in range(1, 4)
        ],
    }
    cliente = ClienteGuion([respuesta(llamadas=[llamada(texto)]), respuesta(json.dumps(decision))])
    with pytest.raises(FalloAgente) as error:
        OrquestadorAtencion(ServicioGuion(), cliente, CONFIG).atender(
            SolicitudAtencion(solicitud="Atiende esta queja", resena=texto,
                              soluciones_autorizadas=["Revisión técnica"])
        )
    assert error.value.codigo == "respuesta_llm_invalida"
