from django.contrib import admin
from .models import Categoria, Producto, ProductoImagen, ProductoVariante, Resena


class ProductoImagenInline(admin.TabularInline):
    model = ProductoImagen
    extra = 1


class ProductoVarianteInline(admin.TabularInline):
    model = ProductoVariante
    extra = 1


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tenant", "categoria", "precio", "stock", "activo")
    list_filter = ("tenant", "categoria", "activo")
    search_fields = ("nombre", "marca")
    prepopulated_fields = {"slug": ("nombre",)}
    inlines = [ProductoImagenInline, ProductoVarianteInline]


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tenant", "activa")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Resena)
class ResenaAdmin(admin.ModelAdmin):
    list_display = ("producto", "usuario", "puntuacion", "aprobada", "creado_en")
    list_filter = ("aprobada",)
    actions = ["aprobar_resenas"]

    def aprobar_resenas(self, request, queryset):
        queryset.update(aprobada=True)
    aprobar_resenas.short_description = "Aprobar reseñas seleccionadas"
