from django import template
from django.conf import settings

register = template.Library()


@register.filter
def convertir_moneda(valor_cop, moneda_destino):
    """RF-39: convierte un precio (almacenado en COP) a la moneda solicitada."""
    try:
        tasa = settings.CURRENCY_RATES_FROM_COP.get(moneda_destino, 1)
        return round(float(valor_cop) * tasa, 2)
    except (TypeError, ValueError):
        return valor_cop
