"""Chatbot de reglas simple por coincidencia de palabras clave (RF-40)."""
from .models import PreguntaFrecuente

RESPUESTA_DEFECTO = (
    "No tengo una respuesta automática para eso. "
    "¿Quieres que te conecte con un agente de soporte?"
)


def responder(tenant, mensaje_usuario: str) -> str:
    texto = mensaje_usuario.lower()
    faqs = PreguntaFrecuente.objects.filter(tenant=tenant, activa=True)
    for faq in faqs:
        claves = [c.strip().lower() for c in faq.pregunta_clave.split(",")]
        if any(clave in texto for clave in claves if clave):
            return faq.respuesta
    return RESPUESTA_DEFECTO
