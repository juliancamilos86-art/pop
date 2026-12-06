from django.contrib import admin

from .models import Categoria, ListaDeseos, Producto, ProductoImagen, ProductoVariante, Resena


class ProductoImagenInline(admin.TabularInline):
    model = ProductoImagen
    extra = 1


class ProductoVarianteInline(admin.TabularInline):
    """Presentaciones del producto (ej. 50 g, 100 g, 250 g). Cada una puede tener su foto, precio y stock."""
    model = ProductoVariante
    extra = 1
    fields = ("nombre", "valor", "precio", "stock", "sku", "imagen", "orden")


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tenant", "categoria", "precio", "precio_oferta", "stock", "destacado", "activo")
    list_filter = ("tenant", "categoria", "activo", "destacado")
    list_editable = ("destacado", "activo")
    search_fields = ("nombre", "marca", "descripcion")
    prepopulated_fields = {"slug": ("nombre",)}
    inlines = [ProductoImagenInline, ProductoVarianteInline]
    fieldsets = (
        (None, {"fields": ("tenant", "categoria", "nombre", "slug", "descripcion", "marca")}),
        ("Precio e inventario", {"fields": ("precio", "precio_oferta", "stock", "activo")}),
        ("Portada y etiquetas", {"fields": ("destacado", "etiqueta")}),
        ("Uso y advertencias", {"fields": ("modo_uso",)}),
        ("Video", {"fields": ("video_url", "video_titulo", "video_descripcion"), "classes": ("collapse",)}),
    )

    def get_changeform_initial_data(self, request):
        datos = super().get_changeform_initial_data(request)
        tenant = getattr(request, "tenant", None)
        if tenant and "tenant" not in datos:
            datos["tenant"] = tenant.pk
        return datos


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tenant", "activa")
    list_filter = ("tenant", "activa")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Resena)
class ResenaAdmin(admin.ModelAdmin):
    list_display = ("producto", "usuario", "puntuacion", "aprobada", "creado_en")
    list_filter = ("aprobada",)
    actions = ["aprobar_resenas"]

    @admin.action(description="Aprobar reseñas seleccionadas")
    def aprobar_resenas(self, request, queryset):
        queryset.update(aprobada=True)


admin.site.register(ListaDeseos)
