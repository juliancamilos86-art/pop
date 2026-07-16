"""
Integración con Wompi (Bancolombia) — pasarela recomendada para el mercado
colombiano: tarjetas, PSE y Nequi con una sola integración, certificada
PCI-DSS (RNF-07) y con el mejor soporte de PSE del país.

Para compradores internacionales se recomienda añadir Stripe como segunda
pasarela (misma arquitectura de app "payments", solo se agrega
apps/payments/stripe.py con la misma interfaz) — ver README, sección Fase 2.
"""
import hashlib
import requests
from django.conf import settings


def generar_firma_integridad(referencia: str, monto_en_centavos: int, moneda: str) -> str:
    """
    Firma requerida por el Widget/Web Checkout de Wompi para evitar
    manipulación del monto desde el navegador.
    """
    cadena = f"{referencia}{monto_en_centavos}{moneda}{settings.WOMPI_INTEGRITY_SECRET}"
    return hashlib.sha256(cadena.encode()).hexdigest()


def datos_checkout_widget(pago) -> dict:
    """Devuelve el contexto que necesita el template para abrir el Widget de Wompi."""
    monto_centavos = int(pago.monto * 100)
    return {
        "public_key": settings.WOMPI_PUBLIC_KEY,
        "currency": pago.moneda,
        "amount_in_cents": monto_centavos,
        "reference": pago.referencia,
        "signature_integrity": generar_firma_integridad(pago.referencia, monto_centavos, pago.moneda),
        "redirect_url": settings.WOMPI_REDIRECT_URL if hasattr(settings, "WOMPI_REDIRECT_URL") else "",
    }


def consultar_transaccion(transaction_id: str) -> dict:
    """Consulta el estado real de una transacción en la API de Wompi (RF-32/33)."""
    url = f"{settings.WOMPI_API_BASE}/transactions/{transaction_id}"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json().get("data", {})
