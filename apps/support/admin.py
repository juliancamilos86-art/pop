from django.contrib import admin
from django.utils.html import format_html

from .models import Conversacion, Mensaje, PreguntaFrecuente


@admin.register(PreguntaFrecuente)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("pregunta_clave", "tenant", "activa")
    list_filter = ("tenant", "activa")
    search_fields = ("pregunta_clave", "respuesta")


class MensajeInline(admin.TabularInline):
    """Para responder a un cliente escalado: agrega un mensaje con origen 'Agente'; él lo ve en su chat."""
    model = Mensaje
    extra = 1
    fields = ("origen", "texto", "creado_en")
    readonly_fields = ("creado_en",)


@admin.register(Conversacion)
class ConversacionAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "usuario", "ultimo", "escalada_a_humano", "resuelta", "actualizado_en")
    list_filter = ("tenant", "escalada_a_humano", "resuelta")
    search_fields = ("usuario__username", "mensajes__texto")
    inlines = [MensajeInline]
    actions = ["marcar_resueltas"]

    @admin.display(description="Último mensaje")
    def ultimo(self, obj):
        m = obj.mensajes.order_by("-id").first()
        return format_html("<span title=\"{}\">{}</span>", m.texto, m.texto[:60]) if m else "-"

    @admin.action(description="Marcar como resueltas")
    def marcar_resueltas(self, request, queryset):
        queryset.update(resuelta=True)
