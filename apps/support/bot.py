"""Compatibilidad: el motor actual vive en engine.py. Esta función conserva la interfaz antigua."""
from .engine import Micelio


def responder(tenant, mensaje_usuario: str) -> str:
    return Micelio(tenant).responder(mensaje_usuario).texto
