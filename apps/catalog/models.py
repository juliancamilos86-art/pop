from django.db import models
from django.urls import reverse
from apps.tenants.models import TenantAwareModel


class Categoria(TenantAwareModel):
    nombre = models.CharField(max_length=120)
    slug = models.SlugField()
    activa = models.BooleanField(default=True)

    class Meta:
        unique_together = ("tenant", "slug")
        verbose_name_plural = "Categorías"

    def __str__(self):
        return self.nombre


class Producto(TenantAwareModel):
    categoria = models.ForeignKey(Categoria, on_delete=models.SET_NULL, null=True, related_name="productos")
    nombre = models.CharField(max_length=200)
    slug = models.SlugField()
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(max_digits=12, decimal_places=2)
    marca = models.CharField(max_length=100, blank=True)
    stock = models.PositiveIntegerField(default=0)  # RF-12: inventario
    video_url = models.URLField(blank=True, help_text="Video demostrativo embebible (RF-11)")
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "slug")
        ordering = ["-creado_en"]

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse("catalog:producto_detalle", args=[self.slug])

    @property
    def disponible(self):
        return self.activo and self.stock > 0

    @property
    def calificacion_promedio(self):
        agg = self.resenas.filter(aprobada=True).aggregate(models.Avg("puntuacion"))
        return round(agg["puntuacion__avg"] or 0, 1)


class ProductoImagen(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="imagenes")
    imagen = models.ImageField(upload_to="productos/")
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["orden"]


class ProductoVariante(models.Model):
    """Ej: talla/color (RF-09)."""
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="variantes")
    nombre = models.CharField(max_length=50)   # ej: "Talla"
    valor = models.CharField(max_length=50)    # ej: "M"
    stock = models.PositiveIntegerField(default=0)
    sku = models.CharField(max_length=64, blank=True)

    def __str__(self):
        return f"{self.nombre}: {self.valor}"


class ListaDeseos(models.Model):
    """RF-16: guardar productos favoritos para comprar después."""
    usuario = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="deseos")
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="en_deseos")
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("usuario", "producto")
        verbose_name = "Producto en lista de deseos"
        verbose_name_plural = "Lista de deseos"


class Resena(models.Model):
    """RF-18/RF-19/RF-20: reseñas y moderación."""
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="resenas")
    usuario = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="resenas")
    puntuacion = models.PositiveSmallIntegerField()
    comentario = models.TextField(blank=True)
    foto = models.ImageField(upload_to="resenas/", blank=True, null=True)
    aprobada = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
