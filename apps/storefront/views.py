from xml.sax.saxutils import escape

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from apps.catalog.models import Categoria, Producto

from .colombia import DEPARTAMENTOS
from .models import PaginaInformativa, Suscriptor

UN_ANIO = 60 * 60 * 24 * 365


def _tenant_o_404(request):
    if not getattr(request, "tenant", None):
        raise Http404("Tienda no encontrada.")
    return request.tenant


def _destino_seguro(request, por_defecto="catalog:home"):
    destino = request.POST.get("next") or request.GET.get("next") or request.META.get("HTTP_REFERER", "")
    if destino and url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return destino
    return reverse(por_defecto)


def pagina(request, slug):
    """Página informativa editable (políticas, envíos, cambios y devoluciones...)."""
    tenant = _tenant_o_404(request)
    pag = get_object_or_404(PaginaInformativa, tenant=tenant, slug=slug, activa=True)
    return render(request, "storefront/pagina.html", {"pagina": pag})


@require_POST
def newsletter_subscribe(request):
    """Guarda el correo del pie. Incluye una trampa anti-spam (campo 'website' oculto)."""
    tenant = _tenant_o_404(request)
    if not request.POST.get("website"):
        email = (request.POST.get("email") or "").strip().lower()
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Escribe un correo válido.")
        else:
            _, creado = Suscriptor.objects.get_or_create(tenant=tenant, email=email)
            if creado:
                messages.success(request, "¡Listo! Te avisaremos de nuestras novedades y ofertas.")
            else:
                messages.info(request, "Ese correo ya está suscrito.")
    return redirect(_destino_seguro(request))


def ubicacion(request):
    """Selector de ubicación de envío (departamento y ciudad), guardado en la sesión."""
    siguiente = request.POST.get("next") or request.GET.get("next") or ""
    if not url_has_allowed_host_and_scheme(siguiente, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        siguiente = ""
    actual = request.session.get("ubicacion") or {}
    if request.method == "POST":
        departamento = (request.POST.get("departamento") or "").strip()
        ciudad = (request.POST.get("ciudad") or "").strip()[:60]
        if departamento not in DEPARTAMENTOS or not ciudad:
            messages.error(request, "Elige tu departamento y escribe tu ciudad o municipio.")
            actual = {"departamento": departamento, "ciudad": ciudad}
        else:
            request.session["ubicacion"] = {"departamento": departamento, "ciudad": ciudad}
            if request.POST.get("recordar"):
                request.session.set_expiry(UN_ANIO)
            messages.success(request, f"Ubicación guardada: {ciudad}, {departamento}.")
            return redirect(siguiente or "catalog:home")
    return render(request, "storefront/ubicacion.html", {"departamentos": DEPARTAMENTOS, "actual": actual, "next": siguiente})


def mapa_del_sitio(request):
    tenant = _tenant_o_404(request)
    return render(request, "storefront/mapa.html", {
        "categorias": Categoria.objects.filter(tenant=tenant, activa=True),
        "productos": Producto.objects.filter(tenant=tenant, activo=True).select_related("categoria")[:300],
        "paginas": PaginaInformativa.objects.filter(tenant=tenant, activa=True),
    })


@require_GET
def robots_txt(request):
    lineas = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /carrito/",
        "Disallow: /cuenta/",
        "Disallow: /pedidos/",
        "Disallow: /soporte/",
        f"Sitemap: {request.build_absolute_uri(reverse('storefront:sitemap'))}",
    ]
    return HttpResponse("\n".join(lineas) + "\n", content_type="text/plain; charset=utf-8")


@require_GET
def sitemap_xml(request):
    """sitemap.xml del tenant actual: portada, catálogo, categorías, productos y páginas."""
    tenant = _tenant_o_404(request)
    rutas = [
        (reverse("catalog:home"), "daily", "1.0"),
        (reverse("catalog:producto_lista"), "daily", "0.9"),
    ]
    rutas += [(c.get_absolute_url(), "weekly", "0.8") for c in Categoria.objects.filter(tenant=tenant, activa=True)]
    rutas += [(p.get_absolute_url(), "weekly", "0.9") for p in Producto.objects.filter(tenant=tenant, activo=True)]
    rutas += [(p.get_absolute_url(), "yearly", "0.3") for p in PaginaInformativa.objects.filter(tenant=tenant, activa=True)]
    filas = "".join(
        f"<url><loc>{escape(request.build_absolute_uri(r))}</loc><changefreq>{f}</changefreq><priority>{pr}</priority></url>"
        for r, f, pr in rutas
    )
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{filas}</urlset>'
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")


def error_404(request, exception=None):
    return render(request, "404.html", status=404)


def error_500(request):
    return render(request, "500.html", status=500)
