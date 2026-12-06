"""Compatibilidad: respuesta de Micelio (motor de reglas con el catálogo de la tienda)."""
from .engine import Micelio


def obtener_respuesta_ia(mensaje_usuario, tenant, historial=None):
    return Micelio(tenant).responder(mensaje_usuario).texto
