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

    # --- Contacto y redes (se muestran en el pie, los botones flotantes y el bot) ---
    eslogan = models.CharField(max_length=160, blank=True, default="Hongos y productos naturales con raíz y conciencia")
    whatsapp = models.CharField(
        "WhatsApp", max_length=20, blank=True,
        help_text="Número con indicativo de país y solo dígitos, ej: 573001234567. Es el único medio de pago y de contacto de pedidos.",
    )
    telefono = models.CharField("Teléfono", max_length=30, blank=True)
    email_contacto = models.EmailField("Correo de contacto", blank=True)
    direccion = models.CharField("Dirección", max_length=200, blank=True)
    horario_atencion = models.CharField("Horario de atención", max_length=160, blank=True)
    instagram = models.URLField(blank=True)
    facebook = models.URLField(blank=True)
    tiktok = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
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
