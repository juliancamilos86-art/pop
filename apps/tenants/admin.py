from django.contrib import admin
from .models import Tenant


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("nombre", "dominio", "activo", "moneda_default", "creado_en")
    prepopulated_fields = {"slug": ("nombre",)}
    search_fields = ("nombre", "dominio")
