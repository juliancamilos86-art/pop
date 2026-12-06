import re
from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()

_CLOUDINARY = re.compile(r"^(https?://res\.cloudinary\.com/[^/]+/image/upload/)(?!.*(?:f_auto|q_auto))(.+)$")


@register.filter
def cop(valor):
    """Formato colombiano: 849900 -> $849.900"""
    try:
        n = int(Decimal(str(valor)).quantize(Decimal("1")))
    except (InvalidOperation, ValueError, TypeError):
        return ""
    return "$" + f"{n:,}".replace(",", ".")


@register.filter
def optimizada(imagen, ancho=640):
    """
    URL liviana de una imagen. Si está en Cloudinary pide formato y calidad automáticos y un
    ancho máximo ({{ foto|optimizada:520 }}); en cualquier otro almacenamiento devuelve la URL tal cual.
    """
    try:
        url = imagen.url
    except (ValueError, AttributeError):
        return ""
    try:
        ancho = int(ancho)
    except (TypeError, ValueError):
        ancho = 640
    return _CLOUDINARY.sub(rf"\1f_auto,q_auto,c_limit,w_{ancho}/\2", url)


@register.filter
def estrellas(valor):
    """4.3 -> '★★★★☆' (redondea al entero más cercano)."""
    try:
        n = max(0, min(5, int(round(float(valor or 0)))))
    except (TypeError, ValueError):
        n = 0
    return "★" * n + "☆" * (5 - n)


@register.simple_tag
def query_sin(request, *quitar):
    """Query string actual sin los parámetros indicados (para paginación que conserva filtros)."""
    q = request.GET.copy()
    for k in quitar:
        q.pop(k, None)
    return q.urlencode()


@register.filter
def in_set(valor, conjunto):
    """{{ producto.id|in_set:deseos_ids }}: True si el valor está en el conjunto (False si la vista no lo envió)."""
    try:
        return valor in conjunto
    except TypeError:
        return False
