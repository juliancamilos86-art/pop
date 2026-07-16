from django.contrib.auth.models import AbstractUser
from django.db import models
from apps.tenants.models import Tenant


class User(AbstractUser):
    class Rol(models.TextChoices):
        CLIENTE = "cliente", "Cliente registrado"
        ADMIN = "admin", "Administrador"
        SOPORTE = "soporte", "Agente de soporte"

    # El visitante (no autenticado) no requiere modelo.
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.CLIENTE)
    telefono = models.CharField(max_length=30, blank=True)
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE, related_name="usuarios",
        null=True, blank=True,
        help_text="Tienda a la que pertenece este usuario (null para superusuarios de plataforma).",
    )
    idioma_preferido = models.CharField(max_length=5, default="es")
    moneda_preferida = models.CharField(max_length=3, default="COP")
    dos_factores_activo = models.BooleanField(
        default=False, verbose_name="Verificación en 2 pasos por correo (RF-06)"
    )

    def __str__(self):
        return self.email or self.username


class Direccion(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name="direcciones")
    etiqueta = models.CharField(max_length=50, default="Casa")
    linea1 = models.CharField(max_length=255)
    linea2 = models.CharField(max_length=255, blank=True)
    ciudad = models.CharField(max_length=100)
    departamento = models.CharField(max_length=100)
    pais = models.CharField(max_length=100, default="Colombia")
    codigo_postal = models.CharField(max_length=20, blank=True)
    predeterminada = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Dirección"
        verbose_name_plural = "Direcciones"

    def __str__(self):
        return f"{self.etiqueta} - {self.ciudad}"
