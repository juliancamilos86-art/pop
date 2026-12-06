import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.storefront.models import BannerHome, BannerPromo, PaginaInformativa, TarjetaGuia

from . import services
from .forms import ResenaForm
from .models import Categoria, ListaDeseos, Producto

POR_PAGINA = 12
ORDENES = [
    ("novedad", "Más recientes"),
    ("destacados", "Destacados primero"),
    ("precio_asc", "Precio: menor a mayor"),
    ("precio_desc", "Precio: mayor a menor"),
    ("nombre", "Nombre A-Z"),
]
_ORDEN_SQL = {
    "novedad": ("-creado_en",),
    "destacados": ("-destacado", "-creado_en"),
    "precio_asc": ("precio", "-creado_en"),
    "precio_desc": ("-precio", "-creado_en"),
    "nombre": ("nombre",),
}

GUIAS_POR_DEFECTO = [
    {"etiqueta": "Bienestar", "titulo": "Hongos funcionales: ¿cuál es para ti?", "enlace_texto": "Ver hongos →", "q": "hongo"},
    {"etiqueta": "Cocina", "titulo": "Sabor umami: hongos para tu mesa", "enlace_texto": "Ver comestibles →", "q": "shiitake"},
    {"etiqueta": "Cultivo", "titulo": "Empieza tu propio cultivo en casa", "enlace_texto": "Ver kits →", "q": "cultivo"},
]


def _qs_base(request):
    tenant = getattr(request, "tenant", None)
    if not tenant:
        return Producto.objects.none()
    return (
        Producto.objects.filter(tenant=tenant, activo=True)
        .select_related("categoria", "tenant")
        .prefetch_related("imagenes", "variantes")
    )


def _listar(request, qs):
    """Aplica orden y paginación; deja las promociones vigentes ya calculadas en la página."""
    orden = request.GET.get("orden") if request.GET.get("orden") in _ORDEN_SQL else "novedad"
    paginator = Paginator(qs.order_by(*_ORDEN_SQL[orden]), POR_PAGINA)
    pagina = paginator.get_page(request.GET.get("page"))
    pagina.object_list = services.attach_promociones(pagina.object_list, request.tenant)
    return pagina, orden


def _guias(request):
    tarjetas = list(TarjetaGuia.objects.filter(tenant=request.tenant, activo=True)[:3])
    if tarjetas:
        return [
            {"etiqueta": g.etiqueta, "titulo": g.titulo, "enlace_texto": g.enlace_texto,
             "enlace": g.enlace or reverse("catalog:producto_lista"), "imagen": g.imagen}
            for g in tarjetas
        ]
    lista = reverse("catalog:producto_lista")
    return [{**g, "enlace": f"{lista}?q={g['q']}", "imagen": None} for g in GUIAS_POR_DEFECTO]


def home(request):
    tenant = getattr(request, "tenant", None)
    if not tenant:
        return render(request, "catalog/home.html", {"sin_tienda": True})

    base = _qs_base(request)
    ahora = timezone.now()

    nuevos = services.attach_promociones(base.order_by("-creado_en")[:12], tenant)
    destacados = services.attach_promociones(base.filter(destacado=True).order_by("-creado_en")[:8], tenant)

    # Ofertas: promociones vigentes (por producto o categoría) y precios de oferta manuales.
    vigentes = services.promociones_vigentes(tenant)
    ids_prod = [pr.producto_id for pr in vigentes if pr.producto_id]
    ids_cat = [pr.categoria_id for pr in vigentes if pr.categoria_id and not pr.producto_id]
    filtro_oferta = Q(precio_oferta__isnull=False)
    if ids_prod:
        filtro_oferta |= Q(id__in=ids_prod)
    if ids_cat:
        filtro_oferta |= Q(categoria_id__in=ids_cat)
    ofertas = [p for p in services.attach_promociones(base.filter(filtro_oferta)[:24], tenant) if p.tiene_descuento][:8]

    promo_cuenta = next(
        (pr for pr in sorted((v for v in vigentes if v.mostrar_cuenta_regresiva and v.fecha_fin and v.fecha_fin > ahora),
                             key=lambda v: v.fecha_fin)),
        None,
    )

    recomendados = services.attach_promociones(list(services.recomendados_para_usuario(request)[:8]), tenant)
    categorias = list(Categoria.objects.filter(tenant=tenant, activa=True)[:8])
    categorias_nuevos = []
    for prod in nuevos:
        if prod.categoria and prod.categoria not in categorias_nuevos:
            categorias_nuevos.append(prod.categoria)

    return render(request, "catalog/home.html", {
        "banners": BannerHome.objects.filter(tenant=tenant, activo=True),
        "categorias": categorias,
        "destacados": destacados,
        "ofertas": ofertas,
        "promo_cuenta": promo_cuenta,
        "nuevos": nuevos,
        "categorias_nuevos": categorias_nuevos,
        "recomendados": recomendados,
        "promos": list(BannerPromo.objects.filter(tenant=tenant, activo=True)[:2]),
        "guias": _guias(request),
        # Compatibilidad con la plantilla anterior
        "productos": nuevos,
    })


def producto_lista(request):
    """RF-08: listado con búsqueda (nombre, descripción, marca, categoría), filtro, orden y paginación."""
    qs = _qs_base(request)
    q = (request.GET.get("q") or "").strip()[:100]
    for palabra in q.split():
        qs = qs.filter(
            Q(nombre__icontains=palabra) | Q(descripcion__icontains=palabra)
            | Q(marca__icontains=palabra) | Q(categoria__nombre__icontains=palabra)
        )
    categoria_slug = request.GET.get("categoria") or ""
    if categoria_slug:
        qs = qs.filter(categoria__slug=categoria_slug)
    pagina, orden = _listar(request, qs)
    categorias = Categoria.objects.filter(tenant=request.tenant, activa=True) if request.tenant else Categoria.objects.none()
    return render(request, "catalog/producto_lista.html", {
        "page_obj": pagina, "categorias": categorias, "q": q, "orden": orden, "ordenes": ORDENES,
        "categoria_activa": categoria_slug,
    })


def categoria_detalle(request, slug):
    """Landing por categoría."""
    if not getattr(request, "tenant", None):
        raise Http404
    categoria = get_object_or_404(Categoria, tenant=request.tenant, slug=slug, activa=True)
    pagina, orden = _listar(request, _qs_base(request).filter(categoria=categoria))
    return render(request, "catalog/categoria_detalle.html", {
        "categoria": categoria, "page_obj": pagina, "orden": orden, "ordenes": ORDENES,
        "categorias": Categoria.objects.filter(tenant=request.tenant, activa=True),
    })


def producto_detalle(request, slug):
    tenant = getattr(request, "tenant", None)
    if not tenant:
        raise Http404
    producto = get_object_or_404(_qs_base(request), slug=slug)
    producto = services.attach_promociones([producto], tenant)[0]

    relacionados = list(_qs_base(request).filter(categoria=producto.categoria).exclude(pk=producto.pk)[:4]) if producto.categoria_id else []
    if len(relacionados) < 4:
        ya = [r.id for r in relacionados] + [producto.id]
        relacionados += list(_qs_base(request).exclude(id__in=ya)[: 4 - len(relacionados)])
    relacionados = services.attach_promociones(relacionados, tenant)

    imagenes = list(producto.imagenes.all())
    presentaciones = producto.presentaciones
    datos_variantes = {
        str(v.id): {
            "imagen": v.imagen.url if v.imagen else "",
            "precio": int(v.precio_actual),
            "precio_antes": int(v.precio_base),
            "stock": v.stock,
        }
        for v in presentaciones
    }
    en_deseos = request.user.is_authenticated and ListaDeseos.objects.filter(usuario=request.user, producto=producto).exists()
    resenas = [r for r in producto.resenas.select_related("usuario").all() if r.aprobada or request.user.is_staff]
    return render(request, "catalog/producto_detalle.html", {
        "producto": producto,
        "imagenes": imagenes,
        "presentaciones": presentaciones,
        "datos_variantes": json.dumps(datos_variantes),
        "relacionados": relacionados,
        "en_deseos": en_deseos,
        "resenas": resenas,
        "form_resena": ResenaForm(),
    })


@login_required
@require_POST
def crear_resena(request, slug):
    producto = get_object_or_404(Producto, tenant=request.tenant, slug=slug, activo=True)
    if producto.resenas.filter(usuario=request.user).exists():
        messages.warning(request, "Ya dejaste una reseña para este producto.")
        return redirect(producto.get_absolute_url())
    form = ResenaForm(request.POST, request.FILES)
    if form.is_valid():
        resena = form.save(commit=False)
        resena.producto = producto
        resena.usuario = request.user
        resena.aprobada = request.user.is_staff  # el staff publica directo; los clientes pasan por moderación
        resena.save()
        messages.success(request, "¡Reseña publicada!" if resena.aprobada else "¡Gracias! Tu reseña será revisada antes de publicarse.")
    else:
        messages.error(request, "Revisa los datos de tu reseña.")
    return redirect(producto.get_absolute_url())


@login_required
def lista_deseos(request):
    deseos = ListaDeseos.objects.filter(usuario=request.user).select_related("producto").prefetch_related("producto__imagenes")
    return render(request, "catalog/lista_deseos.html", {"deseos": deseos})


@login_required
@require_POST
def alternar_deseo(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id, tenant=request.tenant)
    item, creado = ListaDeseos.objects.get_or_create(usuario=request.user, producto=producto)
    if creado:
        messages.success(request, "Se guardó en tu lista de deseos.")
    else:
        item.delete()
        messages.info(request, "Se quitó de tu lista de deseos.")
    destino = request.META.get("HTTP_REFERER", "")
    if not (destino and url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}, require_https=request.is_secure())):
        destino = reverse("catalog:home")
    return redirect(destino)


def _pagina_legal(request, slug, plantilla):
    """Usa la página editable del admin si existe; si no, la plantilla estática original."""
    tenant = getattr(request, "tenant", None)
    pag = PaginaInformativa.objects.filter(tenant=tenant, slug=slug, activa=True).first() if tenant else None
    if pag:
        return render(request, "storefront/pagina.html", {"pagina": pag})
    return render(request, plantilla)


def privacidad(request):
    return _pagina_legal(request, "politica-de-privacidad", "legal/privacidad.html")


def terminos(request):
    return _pagina_legal(request, "terminos-y-condiciones", "legal/terminos.html")
