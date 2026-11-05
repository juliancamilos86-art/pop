from .micelio_local import obtener_respuesta_local

def obtener_respuesta_ia(mensaje_usuario, tenant, historial=None):
    """
    Micelio local: responde basándose en la base de datos y conocimiento general.
    """
    return obtener_respuesta_local(mensaje_usuario, tenant)