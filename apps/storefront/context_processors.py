from django.conf import settings

from apps.catalog.models import Categoria

from . import contacto
from .models import ConfiguracionTienda, PaginaInformativa

LEGAL_SLUGS = ("politica-de-privacidad", "terminos-y-condiciones", "politica-de-cookies", "garantias")


def configuracion_de(tenant):
    """Configuración de la tienda; si aún no existe devuelve una sin guardar con los textos por defecto."""
    if tenant is None:
        return ConfiguracionTienda()
    return ConfiguracionTienda.objects.filter(tenant=tenant).first() or ConfiguracionTienda(tenant=tenant)


def storefront(request):
    """Datos globales para plantillas: configuración, contacto, redes, categorías y páginas del pie."""
    tenant = getattr(request, "tenant", None)
    config = configuracion_de(tenant)
    numero = contacto.whatsapp_de(tenant)
    nombre = tenant.nombre if tenant else "BIOMA"
    paginas = list(PaginaInformativa.objects.filter(tenant=tenant, activa=True)) if tenant else []
    categorias = list(Categoria.objects.filter(tenant=tenant, activa=True)[:6]) if tenant else []
    mensaje = f"Hola {nombre}, quiero información sobre sus productos."
    return {
        "config": config,
        "site_name": nombre,
        "site_tagline": getattr(tenant, "eslogan", "") if tenant else "",
        "site_url": getattr(settings, "SITE_URL", ""),
        "site_whatsapp_number": numero,
        "site_whatsapp_message": mensaje,
        "site_whatsapp_url": contacto.url_whatsapp(numero, mensaje),
        "site_phone": getattr(tenant, "telefono", ""),
        "site_email": getattr(tenant, "email_contacto", "") or "",
        "site_address": getattr(tenant, "direccion", ""),
        "site_hours": getattr(tenant, "horario_atencion", ""),
        "site_instagram_url": getattr(tenant, "instagram", ""),
        "site_facebook_url": getattr(tenant, "facebook", ""),
        "site_tiktok_url": getattr(tenant, "tiktok", ""),
        "site_youtube_url": getattr(tenant, "youtube", ""),
        "nav_categorias": categorias,
        "paginas_footer": [p for p in paginas if p.en_pie],
        "paginas_legales": [p for p in paginas if p.slug in LEGAL_SLUGS],
        "ubicacion": request.session.get("ubicacion"),
    }
