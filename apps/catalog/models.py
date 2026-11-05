from django.db import models
from django.urls import reverse
from apps.tenants.models import TenantAwareModel


class Categoria(TenantAwareModel):
    nombre = models.CharField(max_length=120)
    slug = models.SlugField()
    activa = models.BooleanField(default=True)
    imagen = models.ImageField(upload_to="categorias/", blank=True, null=True,
                               help_text="Imagen que se muestra en el listado (opcional).")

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
    stock = models.PositiveIntegerField(default=0)
    video_url = models.URLField(blank=True, help_text="Video demostrativo embebible")
    video_titulo = models.CharField(max_length=200, blank=True, help_text="Título que aparece sobre el video")
    video_descripcion = models.TextField(blank=True, help_text="Descripción breve del video")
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
    def get_video_embed(self):
        if not self.video_url:
            return ""
        url = self.video_url.strip()
        vid = ""
        
        if "youtube.com/watch" in url:
            vid = url.split("v=")[-1].split("&")[0]
        elif "youtu.be/" in url:
            vid = url.split("youtu.be/")[-1].split("?")[0]
        elif "youtube.com/embed/" in url:
            vid = url.split("embed/")[-1].split("?")[0]
            
        if vid:
            # Usar youtube-nocookie y añadir origin para evitar el error 153
            return f"https://www.youtube-nocookie.com/embed/{vid}?origin=https://bioma.onrender.com"
            
        # Vimeo
        if "vimeo.com/" in url and "player.vimeo.com" not in url:
            vid = url.split("vimeo.com/")[-1].split("?")[0]
            return f"https://player.vimeo.com/video/{vid}"
            
        return url
    @property
    def calificacion_promedio(self):
        agg = self.resenas.filter(aprobada=True).aggregate(models.Avg("puntuacion"))
        return round(agg["puntuacion__avg"] or 0, 1)

class ProductoImagen(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="imagenes")
    imagen = models.ImageField(upload_to="productos/", max_length=255)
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
    foto = models.ImageField(upload_to="resenas/", blank=True, null=True, max_length=255)
    aprobada = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
