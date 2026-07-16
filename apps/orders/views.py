from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect
from django.contrib import messages
from django.db.models import Sum, Count
from apps.cart.cart import Carrito
from apps.promotions.models import Cupon
from .models import Pedido, PedidoItem


@login_required
def checkout(request):
    carrito = Carrito(request)
    if len(carrito) == 0:
        messages.warning(request, "Tu carrito está vacío.")
        return redirect("catalog:home")

    descuento = 0
    cupon_codigo = request.session.get("cupon_codigo", "")
    if cupon_codigo and request.tenant:
        cupon = Cupon.objects.filter(tenant=request.tenant, codigo__iexact=cupon_codigo).first()
        if cupon:
            valido, _msg = cupon.es_valido(carrito.total())
            if valido:
                descuento = cupon.calcular_descuento(carrito.total())

    if request.method == "POST":
        # RF-21/22/23: aplicar/quitar cupón desde el propio checkout
        if "aplicar_cupon" in request.POST:
            codigo = request.POST.get("codigo_cupon", "").strip()
            cupon = Cupon.objects.filter(tenant=request.tenant, codigo__iexact=codigo).first() if request.tenant else None
            if not cupon:
                messages.error(request, "Ese cupón no existe.")
            else:
                valido, msg = cupon.es_valido(carrito.total())
                if valido:
                    request.session["cupon_codigo"] = cupon.codigo
                    messages.success(request, f"Cupón {cupon.codigo} aplicado.")
                else:
                    messages.error(request, msg)
            return redirect("orders:checkout")

        direccion = request.POST.get("direccion")
        ciudad = request.POST.get("ciudad")
        costo_envio = 0  # placeholder: RF-28 calculará según transportadora/peso
        subtotal = carrito.total()

        pedido = Pedido.objects.create(
            tenant=request.tenant,
            usuario=request.user,
            direccion_envio=direccion,
            ciudad=ciudad,
            costo_envio=costo_envio,
            subtotal=subtotal,
            descuento=descuento,
            cupon_codigo=cupon_codigo,
            total=subtotal - descuento + costo_envio,
            moneda=request.tenant.moneda_default if request.tenant else "COP",
        )
        for item in carrito:
            PedidoItem.objects.create(
                pedido=pedido,
                producto=item["producto"],
                nombre_producto=item["producto"].nombre,
                precio_unitario=item["producto"].precio,
                cantidad=item["cantidad"],
            )
        if cupon_codigo:
            cupon_obj = Cupon.objects.filter(tenant=request.tenant, codigo=cupon_codigo).first()
            if cupon_obj:
                cupon_obj.usos_actuales += 1
                cupon_obj.save(update_fields=["usos_actuales"])
        request.session.pop("cupon_codigo", None)
        carrito.limpiar()
        return redirect("payments:iniciar", pedido_id=pedido.id)

    return render(request, "orders/checkout.html", {
        "carrito": carrito, "descuento": descuento, "cupon_codigo": cupon_codigo,
        "total_final": carrito.total() - descuento,
    })


@user_passes_test(lambda u: u.is_staff)
def reporte_ventas(request):
    """RF-49: reporte básico de ventas para administradores."""
    pedidos = Pedido.objects.filter(tenant=request.tenant, estado=Pedido.Estado.CONFIRMADO)
    total_ventas = pedidos.aggregate(total=Sum("total"))["total"] or 0
    top_productos = (
        PedidoItem.objects.filter(pedido__in=pedidos)
        .values("nombre_producto")
        .annotate(unidades=Sum("cantidad"))
        .order_by("-unidades")[:10]
    )
    pedidos_por_estado = (
        Pedido.objects.filter(tenant=request.tenant)
        .values("estado")
        .annotate(total=Count("id"))
    )
    return render(request, "orders/reporte_ventas.html", {
        "total_ventas": total_ventas, "top_productos": top_productos,
        "pedidos_por_estado": pedidos_por_estado,
    })


@login_required
def mis_pedidos(request):
    pedidos = Pedido.objects.filter(usuario=request.user).order_by("-creado_en")
    return render(request, "orders/mis_pedidos.html", {"pedidos": pedidos})


@login_required
def detalle_pedido(request, pedido_id):
    pedido = Pedido.objects.get(id=pedido_id, usuario=request.user)
    return render(request, "orders/detalle_pedido.html", {"pedido": pedido})
