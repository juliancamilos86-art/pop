from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from apps.catalog.models import Producto
from .cart import Carrito


def ver_carrito(request):
    carrito = Carrito(request)
    return render(request, "cart/carrito.html", {"carrito": carrito})


@require_POST
def agregar(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id, tenant=request.tenant)
    cantidad = int(request.POST.get("cantidad", 1))
    Carrito(request).agregar(producto, cantidad)
    return redirect("cart:ver_carrito")


@require_POST
def actualizar(request, producto_id):
    cantidad = int(request.POST.get("cantidad", 1))
    Carrito(request).actualizar(producto_id, cantidad)
    return redirect("cart:ver_carrito")


@require_POST
def eliminar(request, producto_id):
    Carrito(request).eliminar(producto_id)
    return redirect("cart:ver_carrito")
