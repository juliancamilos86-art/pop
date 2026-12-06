"""
Contenido editable de la tienda (portada, banners, páginas informativas, boletín).

Todo es por tenant: cada tienda de BIOMA edita su propia portada desde /admin sin
tocar código. Los textos por defecto están pensados para BIOMA (hongos y productos
naturales), de modo que la portada se ve completa aun sin haber cargado nada.
"""
from django.db import models
from django.urls import reverse

from apps.tenants.models import TenantAwareModel


class ConfiguracionTienda(TenantAwareModel):
    """Una fila por tienda: textos de la portada, franja de anuncio y datos de la empresa."""

    # --- Hero ---
    hero_titulo = models.CharField("Título del hero", max_length=200, default="Conecta con la naturaleza")
    hero_subtitulo = models.TextField(
        "Subtítulo del hero", blank=True,
        default="Descubre nuestra selección de hongos, tés y productos naturales cultivados con raíz y conciencia.",
    )
    hero_boton_texto = models.CharField("Texto del botón", max_length=50, default="Ver catálogo completo")
    hero_imagen = models.ImageField("Imagen del hero (opcional)", upload_to="portada/", max_length=255, blank=True, null=True)

    # --- Franja de anuncio ---
    anuncio_activo = models.BooleanField("Mostrar franja de anuncio", default=True)
    anuncio_texto = models.CharField(
        "Texto de la franja de anuncio", max_length=150,
        default="Envíos a todo el país · Pedido y pago directo por WhatsApp",
    )

    # --- Beneficios ---
    beneficio_1 = models.CharField("Beneficio 1", max_length=100, default="CULTIVADO CON CONCIENCIA")
    beneficio_2 = models.CharField("Beneficio 2", max_length=100, default="ATENCIÓN PERSONAL POR WHATSAPP")
    beneficio_3 = models.CharField("Beneficio 3", max_length=100, default="ENVÍOS A TODO EL PAÍS")
    stats_texto = models.CharField(
        "Frase de confianza", max_length=160,
        default="Hongos y productos naturales con trazabilidad, atención cercana y pago seguro por WhatsApp",
    )

    # --- Secciones ---
    categorias_titulo = models.CharField(max_length=100, default="Explora por categoría")
    destacados_titulo = models.CharField(max_length=100, default="Los favoritos de BIOMA")
    ofertas_titulo = models.CharField(max_length=100, default="Ofertas especiales")
    ofertas_subtitulo = models.CharField(max_length=200, blank=True, default="Aprovecha nuestros descuentos por tiempo limitado.")
    nuevos_titulo = models.CharField(max_length=100, default="Productos recién llegados")
    nuevos_subtitulo = models.CharField(max_length=200, blank=True, default="Lo último que brotó en nuestro catálogo.")
    recomendados_titulo = models.CharField(max_length=100, default="Recomendados para ti")
    guias_titulo = models.CharField(max_length=100, default="Aprende del mundo fungi")

    # --- Texto destacado ---
    testimonio_texto = models.TextField(
        "Texto destacado", blank=True,
        default="Cada producto nace de un cultivo cuidadoso: respeto por el hongo, por la tierra y por quien lo recibe.",
    )
    testimonio_autor = models.CharField("Firma", max_length=80, blank=True, default="BIOMA")
    testimonio_dato = models.CharField("Dato opcional", max_length=80, blank=True)

    # --- Inspiración ---
    inspiracion_titulo = models.CharField(max_length=100, default="Del micelio a tu mesa")
    inspiracion_texto = models.TextField(blank=True, default="Momentos reales de nuestra comunidad. Etiquétanos en redes para aparecer aquí.")
    inspiracion_imagen_1 = models.ImageField(upload_to="portada/", max_length=255, blank=True, null=True)
    inspiracion_imagen_2 = models.ImageField(upload_to="portada/", max_length=255, blank=True, null=True)
    inspiracion_imagen_3 = models.ImageField(upload_to="portada/", max_length=255, blank=True, null=True)

    # --- Compras por volumen y llamado final ---
    mayorista_titulo = models.CharField(max_length=120, default="¿Compras por volumen o para tu negocio?")
    mayorista_texto = models.TextField(blank=True, default="Restaurantes, tiendas naturistas y eventos: te cotizamos por volumen con entrega programada.")
    mayorista_boton = models.CharField(max_length=50, default="Cotizar por WhatsApp")
    cta_titulo = models.CharField(max_length=120, default="Lleva la naturaleza a tu casa")
    cta_texto = models.TextField(blank=True, default="Escríbenos y un asesor te ayuda a elegir, confirma tu pedido y coordina el envío.")

    # --- Pago ---
    medios_pago = models.CharField(
        "Medios de pago", max_length=200, default="Pago y confirmación por WhatsApp",
        help_text="Se muestra en el pie y la portada. Separados por coma.",
    )
    instrucciones_pago = models.TextField(
        "Instrucciones de pago", blank=True,
        default="Al confirmar tu pedido se abre WhatsApp con el resumen. Un asesor confirma disponibilidad, costo de envío y te indica cómo pagar.",
    )

    # --- Salud y uso ---
    aviso_salud = models.CharField(
        "Aviso en la ficha de producto", max_length=250, blank=True,
        default="Complemento natural. No es un medicamento ni reemplaza el consejo de un profesional de la salud.",
    )

    # --- Empresa ---
    empresa_razon_social = models.CharField(max_length=150, blank=True)
    empresa_nit = models.CharField(max_length=30, blank=True)

    class Meta:
        verbose_name = "Configuración de la tienda"
        verbose_name_plural = "Configuración de la tienda"
        constraints = [models.UniqueConstraint(fields=["tenant"], name="unica_config_por_tenant")]

    def __str__(self):
        return f"Configuración de {self.tenant}"

    @property
    def lista_medios_pago(self):
        return [m.strip() for m in self.medios_pago.split(",") if m.strip()]

    @property
    def inspiracion(self):
        return [i for i in (self.inspiracion_imagen_1, self.inspiracion_imagen_2, self.inspiracion_imagen_3) if i]


class BannerHome(TenantAwareModel):
    """Banner principal del carrusel de la portada."""
    titulo = models.CharField(max_length=120)
    subtitulo = models.CharField(max_length=200, blank=True)
    etiqueta = models.CharField("Etiqueta", max_length=30, blank=True, default="NUEVO")
    imagen = models.ImageField(upload_to="banners/", max_length=255)
    boton_texto = models.CharField(max_length=40, default="Ver más")
    enlace = models.CharField("Enlace del botón", max_length=200, blank=True)
    orden = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Banner principal"
        verbose_name_plural = "Banners principales"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class BannerPromo(TenantAwareModel):
    """Bloque promocional grande bajo los productos (se muestran los 2 primeros activos)."""
    titulo = models.CharField(max_length=120)
    texto = models.CharField(max_length=220, blank=True)
    imagen = models.ImageField(upload_to="promos/", max_length=255, blank=True, null=True)
    boton_texto = models.CharField(max_length=40, default="Ver productos")
    enlace = models.CharField("Enlace del botón", max_length=200, blank=True)
    orden = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Banner promocional"
        verbose_name_plural = "Banners promocionales"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class TarjetaGuia(TenantAwareModel):
    """Tarjetas de aprendizaje de la portada (se muestran las 3 primeras activas)."""
    etiqueta = models.CharField(max_length=40, blank=True)
    titulo = models.CharField(max_length=100)
    enlace_texto = models.CharField(max_length=40, default="Ver más →")
    enlace = models.CharField(max_length=200, blank=True)
    imagen = models.ImageField(upload_to="guias/", max_length=255, blank=True, null=True)
    orden = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Tarjeta de guía"
        verbose_name_plural = "Tarjetas de guía"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class Suscriptor(TenantAwareModel):
    """Correos del formulario de boletín del pie."""
    email = models.EmailField("Correo")
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Suscriptor"
        verbose_name_plural = "Suscriptores"
        ordering = ["-creado"]
        constraints = [models.UniqueConstraint(fields=["tenant", "email"], name="suscriptor_unico_por_tenant")]

    def __str__(self):
        return self.email


class PaginaInformativa(TenantAwareModel):
    """Páginas editables del pie: privacidad, términos, envíos, cambios y devoluciones, etc."""
    titulo = models.CharField(max_length=120)
    slug = models.SlugField()
    contenido = models.TextField(help_text="Un párrafo por línea en blanco.")
    activa = models.BooleanField(default=True)
    en_pie = models.BooleanField("Mostrar en el pie", default=True)
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Página informativa"
        verbose_name_plural = "Páginas informativas"
        ordering = ["orden", "titulo"]
        constraints = [models.UniqueConstraint(fields=["tenant", "slug"], name="pagina_unica_por_tenant")]

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse("storefront:pagina", args=[self.slug])

    @property
    def parrafos(self):
        return [p.strip() for p in self.contenido.split("\n\n") if p.strip()]
