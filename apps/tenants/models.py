from django.db import models


class Tenant(models.Model):
    """
    Representa una tienda/cliente dentro de la plataforma BIOMA.
    Estrategia multi-tenant: fila compartida (shared schema). Cada modelo de
    negocio (Producto, Pedido, etc.) tiene FK a Tenant y todo query se filtra
    por el tenant activo (resuelto en TenantMiddleware por dominio).
    """
    nombre = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    dominio = models.CharField(
        max_length=255, unique=True,
        help_text="Dominio o subdominio exacto usado para resolver esta tienda, ej: tienda1.bioma.com",
    )
    activo = models.BooleanField(default=True)
    logo = models.ImageField(upload_to="tenants/logos/", blank=True, null=True)
    color_primario = models.CharField(max_length=7, default="#20371A")
    color_fondo = models.CharField(max_length=7, default="#FFFFFF")
    moneda_default = models.CharField(max_length=3, default="COP")
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Tienda (Tenant)"
        verbose_name_plural = "Tiendas (Tenants)"

    def __str__(self):
        return self.nombre


class TenantAwareModel(models.Model):
    """Clase base abstracta: todo modelo de negocio hereda de aquí."""
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="+")

    class Meta:
        abstract = True
