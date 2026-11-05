"""
Cliente de la API Nequi Conecta: pagos con notificacion push.

Modos (variable NEQUI_MODE):
  disabled    Pagos apagados (valor por defecto en produccion si no hay credenciales).
  mock        Simulador local, sin red. Solo funciona con DEBUG=True o TESTING.
  sandbox     API de pruebas de Nequi Conecta.
  production  API real (requiere URLs y llaves de Nequi).

Los secretos (NEQUI_CLIENT_SECRET, NEQUI_API_KEY) se leen solo de variables
de entorno y nunca se escriben en logs.
"""
import logging
import re
import time
import uuid
from datetime import datetime, timezone

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger("apps.payments")

PENDIENTE = "PENDING"
APROBADO = "APPROVED"
RECHAZADO = "DECLINED"

PATH_PUSH = "/-services-paymentservice-unregisteredpayment"
PATH_ESTADO = "/-services-paymentservice-getstatuspayment"
PATH_CANCELAR = "/-services-paymentservice-cancelunregisteredpayment"
PATH_REVERSO = "/-services-reverseservices-reversetransaction"

TELEFONO_RE = re.compile(r"^3\d{9}$")
TIMEOUT = (5, 20)
CACHE_TOKEN = "nequi:access_token"


class NequiError(Exception):
    """Error al comunicarse con Nequi o configuracion incompleta."""


def modo():
    return (getattr(settings, "NEQUI_MODE", "") or "disabled").strip().lower()


def _mock_permitido():
    return bool(settings.DEBUG or getattr(settings, "TESTING", False))


def habilitado():
    actual = modo()
    if actual == "mock":
        return _mock_permitido()
    return actual in ("sandbox", "production")


def _asegurar_habilitado():
    if not habilitado():
        raise NequiError("Los pagos con Nequi no estan disponibles en este momento.")


def normalizar_telefono(valor):
    digitos = re.sub(r"\D", "", valor or "")
    if len(digitos) == 12 and digitos.startswith("57"):
        digitos = digitos[2:]
    return digitos if TELEFONO_RE.match(digitos) else None


def nuevo_message_id():
    return str(uuid.uuid4().int % 10 ** 10).zfill(10)


def mapear_estado(codigo):
    codigo = str(codigo).strip()
    if codigo == str(settings.NEQUI_STATUS_APROBADO).strip():
        return APROBADO
    if codigo in [str(c).strip() for c in settings.NEQUI_STATUS_RECHAZADO]:
        return RECHAZADO
    return PENDIENTE


def _validar_configuracion():
    faltan = [
        nombre for nombre in (
            "NEQUI_CLIENT_ID", "NEQUI_CLIENT_SECRET", "NEQUI_API_KEY",
            "NEQUI_AUTH_URI", "NEQUI_API_BASE_PATH",
        ) if not getattr(settings, nombre, "")
    ]
    if faltan:
        raise NequiError("Configuracion de Nequi incompleta: " + ", ".join(faltan))
    if modo() == "production" and (
        "sandbox" in settings.NEQUI_AUTH_URI or "sandbox" in settings.NEQUI_API_BASE_PATH
    ):
        raise NequiError("NEQUI_MODE=production no puede usar URLs de sandbox.")


def _token(renovar=False):
    if not renovar:
        token = cache.get(CACHE_TOKEN)
        if token:
            return token
    try:
        resp = requests.post(
            settings.NEQUI_AUTH_URI,
            data={"grant_type": "client_credentials"},
            auth=(settings.NEQUI_CLIENT_ID, settings.NEQUI_CLIENT_SECRET),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        raise NequiError("No fue posible autenticarse con Nequi.") from exc
    if resp.status_code != 200:
        logger.error("Nequi autenticacion fallida: HTTP %s", resp.status_code)
        raise NequiError("Nequi rechazo la autenticacion.")
    try:
        datos = resp.json()
        token = datos["access_token"]
    except (ValueError, KeyError) as exc:
        raise NequiError("Respuesta de autenticacion de Nequi invalida.") from exc
    vigencia = int(datos.get("expires_in", 3600) or 3600)
    cache.set(CACHE_TOKEN, token, max(30, vigencia - 60))
    return token


def _fecha():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _llamar(path, servicio, operacion, version, rq_nombre, rq, message_id=None):
    _validar_configuracion()
    cuerpo = {
        "RequestMessage": {
            "RequestHeader": {
                "Channel": settings.NEQUI_CHANNEL,
                "RequestDate": _fecha(),
                "MessageID": message_id or nuevo_message_id(),
                "ClientID": settings.NEQUI_CLIENT_ID,
                "Destination": {
                    "ServiceName": servicio,
                    "ServiceOperation": operacion,
                    "ServiceRegion": "C001",
                    "ServiceVersion": version,
                },
            },
            "RequestBody": {"any": {rq_nombre: rq}},
        }
    }
    url = settings.NEQUI_API_BASE_PATH.rstrip("/") + path
    resp = None
    for intento in (1, 2):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {_token(renovar=intento == 2)}",
            "x-api-key": settings.NEQUI_API_KEY,
        }
        try:
            resp = requests.post(url, json=cuerpo, headers=headers, timeout=TIMEOUT)
        except requests.RequestException as exc:
            raise NequiError("No fue posible comunicarse con Nequi.") from exc
        if resp.status_code == 401 and intento == 1:
            cache.delete(CACHE_TOKEN)
            continue
        break
    if resp.status_code != 200:
        logger.error("Nequi %s fallo: HTTP %s", operacion, resp.status_code)
        raise NequiError(f"Nequi respondio HTTP {resp.status_code}.")
    try:
        datos = resp.json()
        mensaje = datos["ResponseMessage"]
        estado = mensaje["ResponseHeader"]["Status"]
    except (ValueError, KeyError, TypeError) as exc:
        raise NequiError("Respuesta inesperada de Nequi.") from exc
    codigo = str(estado.get("StatusCode", ""))
    if codigo != "0":
        logger.warning("Nequi %s: StatusCode=%s %s", operacion, codigo, estado.get("StatusDesc", ""))
        raise NequiError(f"Nequi no acepto la operacion ({codigo}): {estado.get('StatusDesc', '')}".strip())
    return (mensaje.get("ResponseBody") or {}).get("any") or {}


def _mock_estado(transaction_id):
    partes = transaction_id.split("-")
    if len(partes) != 3 or partes[0] != "MOCK":
        raise NequiError("Identificador de transaccion simulada invalido.")
    creado, telefono = int(partes[1]), partes[2]
    if telefono.endswith("0"):
        return RECHAZADO
    if time.time() - creado >= int(getattr(settings, "NEQUI_MOCK_DELAY", 8)):
        return APROBADO
    return PENDIENTE


def enviar_push(telefono, valor, referencia, referencia2="", message_id=None):
    _asegurar_habilitado()
    message_id = message_id or nuevo_message_id()
    if modo() == "mock":
        return {"transaction_id": f"MOCK-{int(time.time())}-{telefono}", "message_id": message_id}
    cuerpo = _llamar(
        PATH_PUSH, "PaymentsService", "unregisteredPayment", "1.2.0", "unregisteredPaymentRQ",
        {
            "phoneNumber": telefono,
            "code": settings.NEQUI_CODE,
            "value": str(int(valor)),
            "reference1": referencia,
            "reference2": referencia2,
            "reference3": "",
        },
        message_id=message_id,
    )
    transaction_id = (cuerpo.get("unregisteredPaymentRS") or {}).get("transactionId")
    if not transaction_id:
        raise NequiError("Nequi no devolvio el identificador de la transaccion.")
    return {"transaction_id": str(transaction_id), "message_id": message_id}


def consultar_estado(transaction_id):
    _asegurar_habilitado()
    if modo() == "mock":
        return _mock_estado(transaction_id)
    cuerpo = _llamar(
        PATH_ESTADO, "PaymentsService", "getStatusPayment", "1.0.0", "getStatusPaymentRQ",
        {"codeQR": transaction_id},
    )
    codigo = (cuerpo.get("getStatusPaymentRS") or {}).get("status")
    if codigo is None:
        raise NequiError("Nequi no devolvio el estado del pago.")
    return mapear_estado(codigo)


def cancelar_push(transaction_id, telefono):
    _asegurar_habilitado()
    if modo() == "mock":
        return
    _llamar(
        PATH_CANCELAR, "PaymentsService", "cancelUnregisteredPayment", "1.0.0",
        "cancelUnregisteredPaymentRQ",
        {"code": settings.NEQUI_CODE, "phoneNumber": telefono, "transactionId": transaction_id},
    )


def reversar(telefono, valor, message_id):
    _asegurar_habilitado()
    if modo() == "mock":
        return
    _llamar(
        PATH_REVERSO, "ReverseServices", "reverseTransaction", "1.0.0", "reversionRQ",
        {
            "phoneNumber": telefono,
            "value": str(int(valor)),
            "code": settings.NEQUI_CODE,
            "messageId": message_id,
        },
    )