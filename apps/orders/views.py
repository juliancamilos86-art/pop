from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.cart.cart import Carrito

from . import services, whatsapp
from .models import Pedido, PedidoItem

ESTADOS_VENTA = [
    Pedido.Estado.CONFIRMADO, Pedido.Estado.EN_PREPARACION, Pedido.Estado.ENVIADO, Pedido.Estado.ENTREGADO,
]


def _datos_iniciales(request):
    u = request.user
    ubic = request.session.get("ubicacion") or {}
    return {
        "nombre": u.get_full_name() or u.username,
        "telefono": getattr(u, "telefono", ""),
        "email": u.email,
        "ciudad": ubic.get("ciudad", ""),
        "direccion": "",
        "notas": "",
    }


@login_required
def checkout(request):
    carrito = Carrito(request)
    if not carrito:
        messages.warning(request, "Tu carrito está vacío.")
        return redirect("catalog:home")

    cupon_codigo = request.session.get("cupon_codigo", "")
    subtotal = carrito.total()
    _, descuento, error_cupon = services.cupon_aplicable(request.tenant, cupon_codigo, subtotal)
    if error_cupon:  # el cupón guardado dejó de ser válido (por ejemplo, el carrito bajó del mínimo)
        request.session.pop("cupon_codigo", None)
        cupon_codigo = ""

    datos = _datos_iniciales(request)
    if request.method == "POST":
        if "aplicar_cupon" in request.POST:
            codigo = request.POST.get("codigo_cupon", "").strip()
            cupon, _, error = services.cupon_aplicable(request.tenant, codigo, subtotal)
            if cupon:
                request.session["cupon_codigo"] = cupon.codigo
                messages.success(request, f"Cupón {cupon.codigo} aplicado.")
            else:
                messages.error(request, error or "Escribe un código de cupón.")
            return redirect("orders:checkout")
        if "quitar_cupon" in request.POST:
            request.session.pop("cupon_codigo", None)
            return redirect("orders:checkout")

        datos = {k: (request.POST.get(k) or "").strip() for k in ("nombre", "telefono", "email", "ciudad", "direccion", "notas")}
        error = None
        if not (datos["nombre"] and datos["telefono"] and datos["ciudad"] and datos["direccion"]):
            error = "Completa tu nombre, teléfono, ciudad y dirección de entrega."
        elif sum(c.isdigit() for c in datos["telefono"]) < 7:
            error = "Escribe un teléfono válido para que el asesor pueda contactarte."
        elif not request.POST.get("acepto_terminos"):
            error = "Debes aceptar los términos y el tratamiento de datos para continuar."
        if error:
            messages.error(request, error)
        else:
            try:
                pedido = services.crear_pedido(
                    tenant=request.tenant, usuario=request.user, carrito=carrito, datos=datos, cupon_codigo=cupon_codigo,
                )
            except services.PedidoInvalido as exc:
                messages.error(request, str(exc))
                return redirect("cart:ver_carrito")
            carrito.limpiar()
            request.session.pop("cupon_codigo", None)
            return redirect(f"{reverse('orders:confirmacion', args=[pedido.id])}?nuevo=1")

    return render(request, "orders/checkout.html", {
        "carrito": carrito, "datos": datos, "descuento": descuento, "cupon_codigo": cupon_codigo,
        "subtotal": subtotal, "total_final": subtotal - descuento,
    })


def _pedido_propio(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id, tenant=request.tenant)
    if pedido.usuario_id != request.user.id and not request.user.is_staff:
        raise Http404
    return pedido


@login_required
def confirmacion(request, pedido_id):
    """Pedido registrado: enlace a WhatsApp con el resumen para confirmar y pagar con un asesor."""
    pedido = _pedido_propio(request, pedido_id)
    return render(request, "orders/confirmacion.html", {
        "pedido": pedido,
        "whatsapp_url": whatsapp.url_pedido(pedido, request.tenant),
        # Solo se ofrece abrir WhatsApp automáticamente justo después de crear el pedido.
        "abrir_solo": request.GET.get("nuevo") == "1" and pedido.estado == Pedido.Estado.PENDIENTE_PAGO,
    })


@user_passes_test(lambda u: u.is_staff)
def reporte_ventas(request):
    """RF-49: reporte básico de ventas para administradores."""
    pedidos = Pedido.objects.filter(tenant=request.tenant, estado__in=ESTADOS_VENTA)
    total_ventas = pedidos.aggregate(total=Sum("total"))["total"] or 0
    top_productos = (
        PedidoItem.objects.filter(pedido__in=pedidos)
        .values("nombre_producto").annotate(unidades=Sum("cantidad")).order_by("-unidades")[:10]
    )
    pedidos_por_estado = Pedido.objects.filter(tenant=request.tenant).values("estado").annotate(total=Count("id"))
    return render(request, "orders/reporte_ventas.html", {
        "total_ventas": total_ventas, "top_productos": top_productos, "pedidos_por_estado": pedidos_por_estado,
    })


@login_required
def mis_pedidos(request):
    pedidos = Pedido.objects.filter(usuario=request.user, tenant=request.tenant).order_by("-creado_en")
    return render(request, "orders/mis_pedidos.html", {"pedidos": pedidos})


@login_required
def detalle_pedido(request, pedido_id):
    pedido = _pedido_propio(request, pedido_id)
    return render(request, "orders/detalle_pedido.html", {
        "pedido": pedido, "whatsapp_url": whatsapp.url_pedido(pedido, request.tenant),
    })
