from django.contrib import admin
from .models import PreguntaFrecuente, Conversacion, Mensaje


@admin.register(PreguntaFrecuente)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("pregunta_clave", "tenant", "activa")


class MensajeInline(admin.TabularInline):
    model = Mensaje
    extra = 0


@admin.register(Conversacion)
class ConversacionAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "usuario", "escalada_a_humano", "resuelta", "creado_en")
    list_filter = ("tenant", "escalada_a_humano", "resuelta")
    inlines = [MensajeInline]
