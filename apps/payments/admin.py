from django.contrib import admin
from .models import Pago


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ("referencia", "pedido", "estado", "metodo", "monto", "moneda", "intentos", "creado_en")
    list_filter = ("estado", "metodo", "pasarela")
    search_fields = ("referencia", "transaccion_id")
