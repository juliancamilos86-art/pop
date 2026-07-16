from django.contrib import admin
from .models import Pedido, PedidoItem


class PedidoItemInline(admin.TabularInline):
    model = PedidoItem
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "usuario", "estado", "total", "moneda", "creado_en")
    list_filter = ("tenant", "estado")
    inlines = [PedidoItemInline]
