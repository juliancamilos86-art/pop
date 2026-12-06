import csv

from django.contrib import admin
from django.http import HttpResponse

from .models import BannerHome, BannerPromo, ConfiguracionTienda, PaginaInformativa, Suscriptor, TarjetaGuia


class PorTenantAdmin(admin.ModelAdmin):
    """Preselecciona la tienda activa al crear un registro desde el admin."""

    def get_changeform_initial_data(self, request):
        datos = super().get_changeform_initial_data(request)
        tenant = getattr(request, "tenant", None)
        if tenant and "tenant" not in datos:
            datos["tenant"] = tenant.pk
        return datos


@admin.register(ConfiguracionTienda)
class ConfiguracionTiendaAdmin(PorTenantAdmin):
    list_display = ("tenant", "anuncio_activo", "hero_titulo")
    fieldsets = (
        (None, {"fields": ("tenant",)}),
        ("Portada (hero)", {"fields": ("hero_titulo", "hero_subtitulo", "hero_boton_texto", "hero_imagen")}),
        ("Franja de anuncio", {"fields": ("anuncio_activo", "anuncio_texto")}),
        ("Beneficios y confianza", {"fields": ("beneficio_1", "beneficio_2", "beneficio_3", "stats_texto")}),
        ("Títulos de secciones", {"fields": (
            "categorias_titulo", "destacados_titulo", "ofertas_titulo", "ofertas_subtitulo",
            "nuevos_titulo", "nuevos_subtitulo", "recomendados_titulo", "guias_titulo")}),
        ("Texto destacado", {"fields": ("testimonio_texto", "testimonio_autor", "testimonio_dato")}),
        ("Inspiración", {"fields": ("inspiracion_titulo", "inspiracion_texto",
                                    "inspiracion_imagen_1", "inspiracion_imagen_2", "inspiracion_imagen_3")}),
        ("Volumen y llamado final", {"fields": ("mayorista_titulo", "mayorista_texto", "mayorista_boton", "cta_titulo", "cta_texto")}),
        ("Pago por WhatsApp", {"fields": ("medios_pago", "instrucciones_pago")}),
        ("Salud", {"fields": ("aviso_salud",)}),
        ("Empresa", {"fields": ("empresa_razon_social", "empresa_nit")}),
    )


@admin.register(BannerHome)
class BannerHomeAdmin(PorTenantAdmin):
    list_display = ("titulo", "tenant", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(BannerPromo)
class BannerPromoAdmin(PorTenantAdmin):
    list_display = ("titulo", "tenant", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(TarjetaGuia)
class TarjetaGuiaAdmin(PorTenantAdmin):
    list_display = ("titulo", "tenant", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(PaginaInformativa)
class PaginaInformativaAdmin(PorTenantAdmin):
    list_display = ("titulo", "slug", "tenant", "activa", "en_pie", "orden")
    list_editable = ("activa", "en_pie", "orden")
    prepopulated_fields = {"slug": ("titulo",)}


@admin.register(Suscriptor)
class SuscriptorAdmin(admin.ModelAdmin):
    list_display = ("email", "tenant", "creado")
    list_filter = ("tenant",)
    search_fields = ("email",)
    date_hierarchy = "creado"
    actions = ["exportar_csv"]

    @admin.action(description="Exportar seleccionados a CSV")
    def exportar_csv(self, request, queryset):
        respuesta = HttpResponse(content_type="text/csv; charset=utf-8")
        respuesta["Content-Disposition"] = 'attachment; filename="suscriptores.csv"'
        respuesta.write("\ufeff")  # BOM para que Excel respete las tildes
        escritor = csv.writer(respuesta)
        escritor.writerow(["correo", "tienda", "fecha"])
        for s in queryset.select_related("tenant").order_by("creado"):
            escritor.writerow([s.email, s.tenant.nombre if s.tenant_id else "", s.creado.strftime("%Y-%m-%d %H:%M")])
        return respuesta
