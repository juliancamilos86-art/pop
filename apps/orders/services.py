"""Creación de pedidos: valida stock, aplica cupón y descuenta inventario de forma atómica."""
from decimal import Decimal

from django.db import transaction
from django.db.models import F

from apps.catalog.models import Producto, ProductoVariante
from apps.promotions.models import Cupon

from .models import Pedido, PedidoItem


class PedidoInvalido(Exception):
    """El pedido no se puede crear (stock, carrito vacío...). El mensaje es apto para mostrar al cliente."""


def cupon_aplicable(tenant, codigo, subtotal):
    """Devuelve (cupon, descuento, mensaje_de_error)."""
    if not (tenant and codigo):
        return None, Decimal(0), ""
    cupon = Cupon.objects.filter(tenant=tenant, codigo__iexact=codigo).first()
    if cupon is None:
        return None, Decimal(0), "Ese cupón no existe."
    valido, mensaje = cupon.es_valido(subtotal)
    if not valido:
        return None, Decimal(0), mensaje
    return cupon, cupon.calcular_descuento(subtotal), ""


@transaction.atomic
def crear_pedido(*, tenant, usuario, carrito, datos, cupon_codigo=""):
    items = carrito.items()
    if not items:
        raise PedidoInvalido("Tu carrito está vacío.")

    subtotal = sum((i["subtotal"] for i in items), Decimal(0))
    cupon, descuento, _ = cupon_aplicable(tenant, cupon_codigo, subtotal)
    if cupon is not None:
        # Bloquea la fila para que dos pedidos simultáneos no superen los usos máximos.
        cupon = Cupon.objects.select_for_update().get(pk=cupon.pk)
        if not cupon.es_valido(subtotal)[0]:
            cupon, descuento = None, Decimal(0)

    pedido = Pedido.objects.create(
        tenant=tenant,
        usuario=usuario,
        direccion_envio=datos["direccion"],
        ciudad=datos["ciudad"],
        nombre_contacto=datos["nombre"],
        telefono=datos["telefono"],
        email_contacto=datos.get("email", ""),
        notas=datos.get("notas", ""),
        acepto_terminos=True,
        costo_envio=0,  # el asesor confirma el costo por WhatsApp
        subtotal=subtotal,
        descuento=descuento,
        cupon_codigo=cupon.codigo if cupon else "",
        total=subtotal - descuento,
        moneda=tenant.moneda_default,
    )
    for item in items:
        producto, variante, cantidad = item["producto"], item["variante"], item["cantidad"]
        if variante:
            filas = ProductoVariante.objects.filter(pk=variante.pk, stock__gte=cantidad).update(stock=F("stock") - cantidad)
        else:
            filas = Producto.objects.filter(pk=producto.pk, stock__gte=cantidad).update(stock=F("stock") - cantidad)
        if not filas:
            nombre = f"{producto.nombre} ({variante.valor})" if variante else producto.nombre
            raise PedidoInvalido(f"No hay stock suficiente de {nombre}. Ajusta la cantidad en tu carrito.")
        PedidoItem.objects.create(
            pedido=pedido,
            producto=producto,
            variante=variante,
            variante_nombre=f"{variante.nombre}: {variante.valor}" if variante else "",
            nombre_producto=producto.nombre,
            precio_unitario=item["precio"],
            cantidad=cantidad,
        )
    if cupon is not None:
        Cupon.objects.filter(pk=cupon.pk).update(usos_actuales=F("usos_actuales") + 1)
    return pedido


def devolver_stock(pedido):
    """Regresa al inventario las unidades de un pedido cancelado."""
    for item in pedido.items.select_related("producto", "variante"):
        if item.variante_id:
            ProductoVariante.objects.filter(pk=item.variante_id).update(stock=F("stock") + item.cantidad)
        elif item.producto_id:
            Producto.objects.filter(pk=item.producto_id).update(stock=F("stock") + item.cantidad)


def retomar_stock(pedido):
    """
    Descuenta de nuevo las unidades de un pedido que se reactiva tras haber sido cancelado, para que cancelar y
    reactivar varias veces no infle el inventario. El stock nunca baja de cero.
    """
    from django.db.models.functions import Greatest
    from django.db.models import Value
    for item in pedido.items.all():
        if item.variante_id:
            ProductoVariante.objects.filter(pk=item.variante_id).update(stock=Greatest(F("stock") - item.cantidad, Value(0)))
        elif item.producto_id:
            Producto.objects.filter(pk=item.producto_id).update(stock=Greatest(F("stock") - item.cantidad, Value(0)))
