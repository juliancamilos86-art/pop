"""Mensaje de pedido para WhatsApp: el pago y la confirmación se coordinan con un asesor."""
from apps.storefront import contacto


def _pesos(valor):
    return "$" + f"{int(round(float(valor))):,}".replace(",", ".")


def construir_mensaje(pedido, nombre_tienda="BIOMA"):
    """Resumen del pedido listo para enviar. Usa saltos de línea y negritas de WhatsApp (*texto*)."""
    lineas = [
        f"Hola {nombre_tienda}, quiero confirmar y pagar mi pedido:",
        "",
        f"*Pedido:* #{pedido.id}",
        f"*Cliente:* {pedido.nombre_contacto or '-'}",
        f"*Teléfono:* {pedido.telefono or '-'}",
        f"*Ciudad:* {pedido.ciudad}",
        f"*Dirección:* {pedido.direccion_envio}",
        "",
        "*Productos:*",
    ]
    for item in pedido.items.all():
        detalle = f" ({item.variante_nombre})" if item.variante_nombre else ""
        lineas.append(f"- {item.cantidad}x {item.nombre_producto}{detalle} · {_pesos(item.precio_unitario)} c/u")
    lineas += ["", f"*Subtotal:* {_pesos(pedido.subtotal)}"]
    if pedido.descuento:
        codigo = f" ({pedido.cupon_codigo})" if pedido.cupon_codigo else ""
        lineas.append(f"*Descuento{codigo}:* -{_pesos(pedido.descuento)}")
    lineas += ["*Envío:* por confirmar", f"*Total productos:* {_pesos(pedido.total)}"]
    if pedido.notas:
        lineas += ["", f"*Notas:* {pedido.notas}"]
    lineas += ["", "Por favor confírmenme disponibilidad, costo de envío y cómo pagar. ¡Gracias!"]
    return "\n".join(lineas)


def url_pedido(pedido, tenant):
    """Enlace wa.me al WhatsApp de la tienda con el pedido. Vacío si la tienda no configuró número."""
    numero = contacto.whatsapp_de(tenant)
    return contacto.url_whatsapp(numero, construir_mensaje(pedido, getattr(tenant, "nombre", "BIOMA")))


def url_cliente(pedido, nombre_tienda="BIOMA"):
    """Enlace para que la tienda escriba al cliente (se usa en el admin)."""
    if not pedido.telefono:
        return ""
    texto = (
        f"Hola {pedido.nombre_contacto or ''}, te escribimos de {nombre_tienda} por tu pedido #{pedido.id}. "
        f"El total de los productos es {_pesos(pedido.total)}."
    )
    return contacto.url_whatsapp(pedido.telefono, texto)
