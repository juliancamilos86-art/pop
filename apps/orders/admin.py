from django.contrib import admin
from django.utils.html import format_html

from . import whatsapp
from .models import Pedido, PedidoItem


class PedidoItemInline(admin.TabularInline):
    model = PedidoItem
    extra = 0
    readonly_fields = ("producto", "variante", "variante_nombre", "nombre_producto", "precio_unitario", "cantidad")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre_contacto", "telefono", "estado", "total", "moneda", "creado_en", "escribir")
    list_filter = ("tenant", "estado", "metodo_pago")
    search_fields = ("id", "nombre_contacto", "telefono", "email_contacto", "usuario__username")
    date_hierarchy = "creado_en"
    inlines = [PedidoItemInline]
    actions = ["marcar_confirmado", "marcar_en_preparacion", "marcar_enviado", "marcar_entregado", "marcar_cancelado"]

    @admin.display(description="WhatsApp")
    def escribir(self, obj):
        url = whatsapp.url_cliente(obj, obj.tenant.nombre)
        return format_html('<a href="{}" target="_blank" rel="noopener">Escribir</a>', url) if url else "-"

    def _cambiar_estado(self, request, queryset, estado, etiqueta):
        # Se guarda uno a uno para que se ejecuten las señales (aviso por correo y devolución de stock).
        n = 0
        for pedido in queryset:
            if pedido.estado != estado:
                pedido.estado = estado
                pedido.save()
                n += 1
        self.message_user(request, f"{n} pedido(s) marcados como {etiqueta}.")

    @admin.action(description="Marcar como confirmado (pago acordado por WhatsApp)")
    def marcar_confirmado(self, request, queryset):
        self._cambiar_estado(request, queryset, Pedido.Estado.CONFIRMADO, "confirmados")

    @admin.action(description="Marcar como en preparación")
    def marcar_en_preparacion(self, request, queryset):
        self._cambiar_estado(request, queryset, Pedido.Estado.EN_PREPARACION, "en preparación")

    @admin.action(description="Marcar como enviado")
    def marcar_enviado(self, request, queryset):
        self._cambiar_estado(request, queryset, Pedido.Estado.ENVIADO, "enviados")

    @admin.action(description="Marcar como entregado")
    def marcar_entregado(self, request, queryset):
        self._cambiar_estado(request, queryset, Pedido.Estado.ENTREGADO, "entregados")

    @admin.action(description="Cancelar y devolver el stock")
    def marcar_cancelado(self, request, queryset):
        self._cambiar_estado(request, queryset, Pedido.Estado.CANCELADO, "cancelados")
