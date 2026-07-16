from django.contrib import admin
from .models import Cupon, Promocion


@admin.register(Cupon)
class CuponAdmin(admin.ModelAdmin):
    list_display = ("codigo", "tenant", "tipo", "valor", "activo", "usos_actuales", "usos_maximos", "fecha_fin")
    list_filter = ("tenant", "activo", "tipo")


@admin.register(Promocion)
class PromocionAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tenant", "categoria", "producto", "porcentaje_descuento", "activa")
    list_filter = ("tenant", "activa")
