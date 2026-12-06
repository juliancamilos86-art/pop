import json
from decimal import ROUND_HALF_UP, Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, F, Max, Min, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.storefront.models import BannerHome, BannerPromo, PaginaInformativa, TarjetaGuia
from apps.storefront.templatetags.tienda import cop, optimizada

from . import red_micelio, services
from .forms import ResenaForm
from .models import Categoria, ListaDeseos, Producto, ProductoVariante

POR_PAGINA = 24   # múltiplo de 2, 3, 4 y 6: las filas quedan completas con cualquier tamaño de ficha
ORDENES = [
    ("novedad", "Más recientes"),
    ("destacados", "Destacados primero"),
    ("precio_asc", "Precio: menor a mayor"),
    ("precio_desc", "Precio: mayor a menor"),
    ("valorados", "Mejor calificados"),
    ("nombre", "Nombre A-Z"),
]
_ORDEN_SQL = {
    "novedad": ("-creado_en",),
    "destacados": ("-destacado", "-creado_en"),
    "precio_asc": ("precio", "-creado_en"),
    "precio_desc": ("-precio", "-creado_en"),
    "valorados": (F("rating_prom").desc(nulls_last=True), "-rating_n", "-creado_en"),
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


def _deseos_ids(request):
    """Ids de los productos que la persona ya guardó, para pintar el corazón de las tarjetas sin una consulta por tarjeta."""
    if not request.user.is_authenticated or not getattr(request, "tenant", None):
        return set()
    return set(ListaDeseos.objects.filter(usuario=request.user, producto__tenant=request.tenant).values_list("producto_id", flat=True))


def _quiere_json(request):
    return request.headers.get("x-requested-with") == "XMLHttpRequest" or "application/json" in request.headers.get("accept", "")


def _entero_positivo(valor):
    try:
        n = int(float(valor))
    except (TypeError, ValueError, OverflowError):
        return None
    return n if 0 <= n < 10**9 else None


def _filtro_ofertas(tenant):
    """Productos con precio de oferta manual o con una promoción vigente (por producto o por categoría)."""
    vigentes = services.promociones_vigentes(tenant)
    filtro = Q(precio_oferta__isnull=False, precio_oferta__lt=F("precio"))
    ids_prod = [pr.producto_id for pr in vigentes if pr.producto_id]
    ids_cat = [pr.categoria_id for pr in vigentes if pr.categoria_id and not pr.producto_id]
    if ids_prod:
        filtro |= Q(id__in=ids_prod)
    if ids_cat:
        filtro |= Q(categoria_id__in=ids_cat)
    return filtro


# Parámetros de la barra de filtros (se pueden quitar uno a uno con las fichas de "filtros activos").
_PARAMS_FILTRO = ("min", "max", "disponible", "oferta")


def _aplicar_filtros(request, qs):
    """Filtros de precio, disponibilidad y ofertas. Devuelve el queryset y las fichas de los filtros activos."""
    activos = []
    get = request.GET

    def quitar(*claves):
        q = get.copy()
        for k in (*claves, "page"):
            q.pop(k, None)
        return request.path + ("?" + q.urlencode() if q else "")

    minimo, maximo = _entero_positivo(get.get("min")), _entero_positivo(get.get("max"))
    if minimo is not None and maximo is not None and minimo > maximo:
        minimo, maximo = maximo, minimo
    if minimo:
        qs = qs.filter(precio__gte=minimo)
        activos.append({"etiqueta": f"Desde ${minimo:,}".replace(",", "."), "quitar": quitar("min")})
    if maximo is not None and get.get("max", "") != "":
        qs = qs.filter(precio__lte=maximo)
        activos.append({"etiqueta": f"Hasta ${maximo:,}".replace(",", "."), "quitar": quitar("max")})
    if get.get("disponible") == "1":
        con_stock = ProductoVariante.objects.filter(stock__gt=0).values("producto_id")
        qs = qs.filter(Q(stock__gt=0) | Q(id__in=con_stock))
        activos.append({"etiqueta": "Disponibles", "quitar": quitar("disponible")})
    if get.get("oferta") == "1":
        qs = qs.filter(_filtro_ofertas(request.tenant))
        activos.append({"etiqueta": "En oferta", "quitar": quitar("oferta")})
    return qs, activos, quitar(*_PARAMS_FILTRO)


def _listar(request, qs):
    """Aplica orden y paginación; deja las promociones vigentes y la calificación ya calculadas en la página."""
    orden = request.GET.get("orden") if request.GET.get("orden") in _ORDEN_SQL else "novedad"
    qs = qs.annotate(
        rating_prom=Avg("resenas__puntuacion", filter=Q(resenas__aprobada=True)),
        rating_n=Count("resenas", filter=Q(resenas__aprobada=True), distinct=True),
    )
    paginator = Paginator(qs.order_by(*_ORDEN_SQL[orden]), POR_PAGINA)
    pagina = paginator.get_page(request.GET.get("page"))
    pagina.object_list = services.attach_promociones(pagina.object_list, request.tenant)
    return pagina, orden


def _contexto_listado(request, base, pagina, orden):
    """Datos comunes de /productos/ y de las categorías: rango de precios, filtros activos y corazones."""
    rango = base.aggregate(minimo=Min("precio"), maximo=Max("precio"))
    return {
        "page_obj": pagina, "orden": orden, "ordenes": ORDENES,
        "rango_min": int(rango["minimo"] or 0), "rango_max": int(rango["maximo"] or 0),
        "valor_min": request.GET.get("min", ""), "valor_max": request.GET.get("max", ""),
        "solo_disponibles": request.GET.get("disponible") == "1", "solo_ofertas": request.GET.get("oferta") == "1",
        "deseos_ids": _deseos_ids(request),
        "ruta": request.path,
    }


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
        "deseos_ids": _deseos_ids(request),
        "red_micelio": red_micelio.especies_para(request),
        # Compatibilidad con la plantilla anterior
        "productos": nuevos,
    })


def producto_lista(request):
    """RF-08: listado con búsqueda (nombre, descripción, marca, categoría), filtros, orden y paginación."""
    base = _qs_base(request)
    qs = base
    q = (request.GET.get("q") or "").strip()[:100]
    for palabra in q.split():
        qs = qs.filter(
            Q(nombre__icontains=palabra) | Q(descripcion__icontains=palabra)
            | Q(marca__icontains=palabra) | Q(categoria__nombre__icontains=palabra)
        )
    categoria_slug = request.GET.get("categoria") or ""
    if categoria_slug:
        qs = qs.filter(categoria__slug=categoria_slug)
    qs, activos, limpiar = _aplicar_filtros(request, qs)
    pagina, orden = _listar(request, qs)
    categorias = Categoria.objects.filter(tenant=request.tenant, activa=True) if request.tenant else Categoria.objects.none()
    contexto = _contexto_listado(request, base, pagina, orden)
    contexto.update({
        "categorias": categorias, "q": q, "categoria_activa": categoria_slug,
        "filtros_activos": activos, "limpiar_filtros": limpiar,
    })
    return render(request, "catalog/producto_lista.html", contexto)


def categoria_detalle(request, slug):
    """Landing por categoría."""
    if not getattr(request, "tenant", None):
        raise Http404
    categoria = get_object_or_404(Categoria, tenant=request.tenant, slug=slug, activa=True)
    base = _qs_base(request).filter(categoria=categoria)
    qs, activos, limpiar = _aplicar_filtros(request, base)
    pagina, orden = _listar(request, qs)
    contexto = _contexto_listado(request, base, pagina, orden)
    contexto.update({
        "categoria": categoria, "categorias": Categoria.objects.filter(tenant=request.tenant, activa=True),
        "filtros_activos": activos, "limpiar_filtros": limpiar,
    })
    return render(request, "catalog/categoria_detalle.html", contexto)


def sugerencias(request):
    """Autocompletado del buscador: hasta 6 productos y 3 categorías que coinciden con lo que se va escribiendo."""
    tenant = getattr(request, "tenant", None)
    q = (request.GET.get("q") or "").strip()[:60]
    if not tenant or len(q) < 2:
        return JsonResponse({"productos": [], "categorias": []})
    productos = services.attach_promociones(
        _qs_base(request).filter(Q(nombre__icontains=q) | Q(marca__icontains=q) | Q(categoria__nombre__icontains=q))
        .order_by("-destacado", "nombre")[:6],
        tenant,
    )
    categorias = Categoria.objects.filter(tenant=tenant, activa=True, nombre__icontains=q)[:3]
    return JsonResponse({
        "productos": [
            {
                "nombre": p.nombre, "url": p.get_absolute_url(), "precio": cop(p.precio_actual),
                "antes": cop(p.precio) if p.tiene_descuento else "", "disponible": p.disponible,
                "imagen": optimizada(p.imagen_principal.imagen, 120) if p.imagen_principal else "",
                "categoria": p.categoria.nombre if p.categoria else "",
            }
            for p in productos
        ],
        "categorias": [{"nombre": c.nombre, "url": c.get_absolute_url()} for c in categorias],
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
    aprobadas = [r for r in resenas if r.aprobada]
    total = len(aprobadas)
    promedio = float((Decimal(sum(r.puntuacion for r in aprobadas)) / total).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)) if total else 0
    distribucion = [
        {"estrellas": n, "cantidad": c, "porcentaje": round(c * 100 / total) if total else 0}
        for n in (5, 4, 3, 2, 1) for c in [sum(1 for r in aprobadas if r.puntuacion == n)]
    ]
    img = producto.imagen_principal
    datos_vista = {
        "id": producto.id, "nombre": producto.nombre, "url": producto.get_absolute_url(),
        "imagen": optimizada(img.imagen, 400) if img else "",
        "precio": int(producto.precio_actual), "antes": int(producto.precio) if producto.tiene_descuento else 0,
    }
    return render(request, "catalog/producto_detalle.html", {
        "datos_vista": datos_vista,
        "resumen_resenas": {"promedio": promedio, "total": total, "distribucion": distribucion},
        "deseos_ids": _deseos_ids(request),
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
    deseos = list(
        ListaDeseos.objects.filter(usuario=request.user)
        .select_related("producto", "producto__categoria")
        .prefetch_related("producto__imagenes", "producto__variantes")
    )
    productos = services.attach_promociones([d.producto for d in deseos], request.tenant) if getattr(request, "tenant", None) else []
    return render(request, "catalog/lista_deseos.html", {
        "deseos": deseos, "productos": productos, "deseos_ids": {d.producto_id for d in deseos},
    })


@login_required
@require_POST
def alternar_deseo(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id, tenant=request.tenant)
    item, creado = ListaDeseos.objects.get_or_create(usuario=request.user, producto=producto)
    if not creado:
        item.delete()
    if _quiere_json(request):
        return JsonResponse({
            "ok": True, "activo": creado,
            "mensaje": "Se guardó en tu lista de deseos." if creado else "Se quitó de tu lista de deseos.",
        })
    (messages.success if creado else messages.info)(
        request, "Se guardó en tu lista de deseos." if creado else "Se quitó de tu lista de deseos.")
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
