from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.models import Producto

from .cart import Carrito


def _quiere_json(request):
    return request.headers.get("x-requested-with") == "XMLHttpRequest" or "application/json" in request.headers.get("accept", "")


def _entero(valor, por_defecto=1):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return por_defecto


def ver_carrito(request):
    return render(request, "cart/carrito.html", {"carrito": Carrito(request)})


@require_POST
def agregar(request, producto_id):
    producto = get_object_or_404(
        Producto.objects.prefetch_related("variantes"), id=producto_id, tenant=request.tenant, activo=True
    )
    carrito = Carrito(request)
    respuesta = {"ok": False, "mensaje": "", "cantidad": len(carrito)}

    variante = None
    presentaciones = producto.presentaciones
    if presentaciones:
        vid = _entero(request.POST.get("variante_id"), 0)
        variante = next((v for v in presentaciones if v.id == vid), None)
        if variante is None:
            respuesta["mensaje"] = "Elige una presentación antes de agregar al carrito."
        elif not variante.disponible:
            respuesta["mensaje"] = f"La presentación {variante.valor} está agotada."
    elif not producto.disponible:
        respuesta["mensaje"] = "Este producto está agotado por ahora."

    if not respuesta["mensaje"]:
        _, ajustada = carrito.agregar(producto, max(1, _entero(request.POST.get("cantidad"), 1)), variante)
        respuesta.update(ok=True, cantidad=len(carrito))
        respuesta["mensaje"] = (
            f"Agregamos lo que hay disponible de {producto.nombre}." if ajustada
            else f"{producto.nombre} se agregó al carrito."
        )

    if _quiere_json(request):
        return JsonResponse(respuesta, status=200 if respuesta["ok"] else 400)
    (messages.success if respuesta["ok"] else messages.error)(request, respuesta["mensaje"])
    return redirect("cart:ver_carrito" if respuesta["ok"] else producto.get_absolute_url())


@require_POST
def actualizar(request, key):
    Carrito(request).actualizar(key, request.POST.get("cantidad", 1))
    return redirect("cart:ver_carrito")


@require_POST
def eliminar(request, key):
    Carrito(request).eliminar(key)
    return redirect("cart:ver_carrito")
