from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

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

    def get_absolute_url(self):
        return reverse("catalog:categoria_detalle", args=[self.slug])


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
    destacado = models.BooleanField(
        default=False, help_text="Aparece en la fila de destacados de la portada."
    )
    etiqueta = models.CharField(
        max_length=30, blank=True, help_text="Insignia corta sobre la foto, ej: NUEVO, MÁS VENDIDO."
    )
    precio_oferta = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Precio de oferta manual (opcional). Si hay una promoción vigente se aplica el menor precio.",
    )
    modo_uso = models.TextField(
        blank=True, help_text="Modo de uso, conservación y advertencias (se muestra en la ficha)."
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "slug")
        ordering = ["-creado_en"]

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse("catalog:producto_detalle", args=[self.slug])

    @property
    def imagen_principal(self):
        """Primera imagen del producto (reutiliza el prefetch de 'imagenes' si existe)."""
        imagenes = list(self.imagenes.all())
        return imagenes[0] if imagenes else None

    @property
    def imagen_secundaria(self):
        """Segunda imagen (se muestra al pasar el cursor por la tarjeta); None si el producto solo tiene una."""
        imagenes = list(self.imagenes.all())
        return imagenes[1] if len(imagenes) > 1 else None

    # ------------------------------------------------------------------
    # Disponibilidad
    # ------------------------------------------------------------------
    @property
    def presentaciones(self):
        """Variantes (presentaciones) del producto; reutiliza el prefetch si existe."""
        return list(self.variantes.all())

    @property
    def stock_total(self):
        """Stock del producto; si tiene presentaciones, la suma de ellas cuando el stock base es 0."""
        variantes = self.presentaciones
        if variantes and not self.stock:
            return sum(v.stock for v in variantes)
        return self.stock

    @property
    def disponible(self):
        return self.activo and self.stock_total > 0

    # ------------------------------------------------------------------
    # Precio vigente (promoción por fechas + oferta manual)
    # ------------------------------------------------------------------
    @property
    def mejor_promocion(self):
        """Promoción vigente de mayor porcentaje que aplica al producto o a su categoría."""
        if not hasattr(self, "_mejor_promo"):
            from apps.promotions.models import Promocion
            ahora = timezone.now()
            alcance = Q(producto=self)
            if self.categoria_id:
                alcance |= Q(categoria_id=self.categoria_id, producto__isnull=True)
            self._mejor_promo = (
                Promocion.objects.filter(tenant_id=self.tenant_id, activa=True, fecha_inicio__lte=ahora)
                .filter(Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=ahora))
                .filter(alcance)
                .order_by("-porcentaje_descuento")
                .first()
            )
        return self._mejor_promo

    def precio_con(self, precio_base=None):
        """Menor precio entre el base, la oferta manual y la promoción vigente (entero en COP)."""
        base = Decimal(precio_base if precio_base is not None else self.precio)
        candidatos = [base]
        if self.precio_oferta and self.precio_oferta < base:
            candidatos.append(self.precio_oferta)
        promo = self.mejor_promocion
        if promo:
            candidatos.append((base * (Decimal(100) - promo.porcentaje_descuento) / Decimal(100)).quantize(Decimal("1")))
        return min(candidatos)

    @property
    def precio_actual(self):
        return self.precio_con()

    @property
    def tiene_descuento(self):
        return self.precio_actual < self.precio

    @property
    def porcentaje_descuento(self):
        if not self.tiene_descuento:
            return 0
        return int(round((1 - self.precio_actual / self.precio) * 100))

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
    def video_miniatura(self):
        """Imagen de portada del video (solo YouTube); vacía si no se puede deducir."""
        embed = self.get_video_embed
        prefijo = "https://www.youtube-nocookie.com/embed/"
        if embed.startswith(prefijo):
            vid = embed[len(prefijo):].split("?")[0]
            if vid:
                return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        return ""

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
    nombre = models.CharField(max_length=50)   # ej: "Presentación" (antes "Talla")
    valor = models.CharField(max_length=50)    # ej: "100 g"
    stock = models.PositiveIntegerField(default=0)
    sku = models.CharField(max_length=64, blank=True)
    precio = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Precio propio de esta presentación (opcional). Si se deja vacío usa el del producto.",
    )
    imagen = models.ImageField(
        upload_to="variantes/", max_length=255, blank=True, null=True,
        help_text="Foto de esta presentación (opcional): se muestra al elegirla en la ficha.",
    )
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["orden", "id"]

    def __str__(self):
        return f"{self.nombre}: {self.valor}"

    @property
    def precio_base(self):
        return self.precio if self.precio is not None else self.producto.precio

    @property
    def precio_actual(self):
        return self.producto.precio_con(self.precio_base)

    @property
    def disponible(self):
        return self.stock > 0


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
