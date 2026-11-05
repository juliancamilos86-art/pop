from django.contrib import admin, messages

from . import nequi, services
from .models import Pago


@admin.action(description="Reversar pago en Nequi (solo pagos aprobados)")
def reversar_pagos(modeladmin, request, queryset):
    for pago in queryset:
        try:
            services.reversar_pago(pago)
            modeladmin.message_user(request, f"{pago.referencia}: pago reversado.", level=messages.SUCCESS)
        except (nequi.NequiError, ValueError) as exc:
            modeladmin.message_user(request, f"{pago.referencia}: {exc}", level=messages.ERROR)


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ("referencia", "pedido", "estado", "pasarela", "monto", "moneda", "telefono_enmascarado", "intentos", "creado_en")
    list_filter = ("estado", "pasarela", "metodo")
    search_fields = ("referencia", "transaccion_id")
    readonly_fields = [f.name for f in Pago._meta.fields]
    actions = [reversar_pagos]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Celular")
    def telefono_enmascarado(self, obj):
        return obj.telefono_enmascarado