from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from .models import Producto, Categoria, ListaDeseos
from . import services


def home(request):
    productos = Producto.objects.filter(
        tenant=request.tenant, activo=True
    ).select_related("categoria")[:12] if request.tenant else Producto.objects.none()
    recomendados = services.recomendados_para_usuario(request)
    return render(request, "catalog/home.html", {"productos": productos, "recomendados": recomendados})


@login_required
def lista_deseos(request):
    deseos = ListaDeseos.objects.filter(usuario=request.user).select_related("producto")
    return render(request, "catalog/lista_deseos.html", {"deseos": deseos})


@login_required
@require_POST
def alternar_deseo(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id, tenant=request.tenant)
    item, creado = ListaDeseos.objects.get_or_create(usuario=request.user, producto=producto)
    if not creado:
        item.delete()
        messages.info(request, "Se quitó de tu lista de deseos.")
    else:
        messages.success(request, "Se guardó en tu lista de deseos.")
    return redirect(request.META.get("HTTP_REFERER", "catalog:home"))


def producto_lista(request):
    # RF-08: listado, filtros y búsqueda
    qs = Producto.objects.filter(tenant=request.tenant, activo=True) if request.tenant else Producto.objects.none()
    q = request.GET.get("q")
    categoria_slug = request.GET.get("categoria")
    if q:
        qs = qs.filter(nombre__icontains=q)
    if categoria_slug:
        qs = qs.filter(categoria__slug=categoria_slug)
    orden = request.GET.get("orden")
    if orden == "precio_asc":
        qs = qs.order_by("precio")
    elif orden == "precio_desc":
        qs = qs.order_by("-precio")

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    categorias = Categoria.objects.filter(tenant=request.tenant, activa=True) if request.tenant else Categoria.objects.none()
    return render(request, "catalog/producto_lista.html", {
        "page_obj": page_obj, "categorias": categorias, "q": q or "",
    })


def producto_detalle(request, slug):
    producto = get_object_or_404(Producto, tenant=request.tenant, slug=slug, activo=True)
    relacionados = Producto.objects.filter(
        tenant=request.tenant, categoria=producto.categoria, activo=True
    ).exclude(pk=producto.pk)[:4]
    en_deseos = (
        request.user.is_authenticated
        and ListaDeseos.objects.filter(usuario=request.user, producto=producto).exists()
    )
    return render(request, "catalog/producto_detalle.html", {
        "producto": producto, "relacionados": relacionados, "en_deseos": en_deseos,
    })
