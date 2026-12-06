"""Compatibilidad: antes contenía el bot basado en expresiones regulares; ahora delega en engine.py."""
from .engine import Micelio


def obtener_respuesta_local(mensaje, tenant):
    return Micelio(tenant).responder(mensaje).texto
