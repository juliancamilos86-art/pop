from .micelio_local import obtener_respuesta_local

def obtener_respuesta_ia(mensaje_usuario, historial=None):
    """
    Ahora Micelio es 100% local. No depende de internet.
    """
    return obtener_respuesta_local(mensaje_usuario)