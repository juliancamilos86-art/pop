from django.db import models
from apps.tenants.models import TenantAwareModel


class PreguntaFrecuente(TenantAwareModel):
    """Base de conocimiento para el chatbot de reglas (RF-40)."""
    pregunta_clave = models.CharField(max_length=200, help_text="Palabras clave separadas por coma, ej: envio,demora,tiempo")
    respuesta = models.TextField()
    activa = models.BooleanField(default=True)

    def __str__(self):
        return self.pregunta_clave


class Conversacion(TenantAwareModel):
    """RF-41/42: cuando el chatbot no resuelve, se escala a un agente humano."""
    usuario = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="conversaciones")
    nombre_contacto = models.CharField(max_length=150, blank=True)
    email_contacto = models.EmailField(blank=True)
    escalada_a_humano = models.BooleanField(default=False)
    resuelta = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-actualizado_en"]

    def __str__(self):
        return f"Conversación #{self.pk}"


class Mensaje(models.Model):
    class Origen(models.TextChoices):
        USUARIO = "usuario", "Usuario"
        BOT = "bot", "Bot"
        AGENTE = "agente", "Agente"

    conversacion = models.ForeignKey(Conversacion, on_delete=models.CASCADE, related_name="mensajes")
    origen = models.CharField(max_length=10, choices=Origen.choices)
    texto = models.TextField()
    meta = models.JSONField(default=dict, blank=True, help_text="Tarjetas de producto, sugerencias y acciones que mostró el bot.")
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["creado_en", "id"]
