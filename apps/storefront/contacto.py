"""Utilidades de contacto: número de WhatsApp de la tienda y enlaces wa.me."""
import re
from urllib.parse import quote

from django.conf import settings

# Los celulares colombianos tienen 10 dígitos y empiezan por 3.
_CELULAR_CO = re.compile(r"^3\d{9}$")
LARGO_MAX_URL = 1800  # wa.me falla con enlaces muy largos


def normalizar_whatsapp(numero):
    """Devuelve solo dígitos con indicativo de país (57 para celulares colombianos de 10 dígitos)."""
    digitos = re.sub(r"\D", "", str(numero or ""))
    if digitos.startswith("00"):
        digitos = digitos[2:]
    if _CELULAR_CO.match(digitos):
        digitos = "57" + digitos
    return digitos if 10 <= len(digitos) <= 15 else ""


def whatsapp_de(tenant):
    """Número de WhatsApp de la tienda: el del tenant o, si falta, la variable SITE_WHATSAPP_NUMBER."""
    propio = normalizar_whatsapp(getattr(tenant, "whatsapp", ""))
    return propio or normalizar_whatsapp(getattr(settings, "SITE_WHATSAPP_NUMBER", ""))


def url_whatsapp(numero, mensaje=""):
    """Enlace wa.me con el mensaje ya codificado. Vacío si no hay número válido."""
    numero = normalizar_whatsapp(numero)
    if not numero:
        return ""
    url = f"https://wa.me/{numero}"
    if mensaje:
        texto = quote(mensaje, safe="")
        # Si el mensaje es demasiado largo, se recorta por líneas completas.
        while len(url) + len(texto) + 6 > LARGO_MAX_URL and "\n" in mensaje:
            mensaje = mensaje.rsplit("\n", 1)[0]
            texto = quote(mensaje, safe="")
        url += f"?text={texto}"
    return url
