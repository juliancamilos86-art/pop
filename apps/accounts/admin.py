from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Direccion


@admin.register(User)
class BiomaUserAdmin(UserAdmin):
    list_display = ("username", "email", "rol", "tenant", "is_active")
    list_filter = ("rol", "tenant", "is_active")
    fieldsets = UserAdmin.fieldsets + (
        ("BIOMA", {"fields": ("rol", "telefono", "tenant", "idioma_preferido", "moneda_preferida")}),
    )


admin.site.register(Direccion)
