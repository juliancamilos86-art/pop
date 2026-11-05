import logging
import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.orders.models import Pedido

from . import nequi
from .models import Pago

logger = logging.getLogger("apps.payments")

INTERVALO_MIN_CONSULTA = 3


def monto_entero(monto):
    return int(Decimal(monto).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def pago_vigente(pedido):
    for pago in pedido.pagos.filter(pasarela="nequi", estado=Pago.Estado.PENDIENTE).order_by("-creado_en"):
        sincronizar_pago(pago)
        pago.refresh_from_db()
        if pago.estado == Pago.Estado.PENDIENTE:
            return pago
    return None


def crear_cobro(pedido, telefono):
    valor = monto_entero(pedido.total)
    if valor <= 0:
        raise nequi.NequiError("El valor del pedido no es valido para el cobro.")
    for previo in pedido.pagos.filter(pasarela="nequi", estado=Pago.Estado.PENDIENTE):
        cancelar_pago(previo)
    message_id = nequi.nuevo_message_id()
    pago = Pago.objects.create(
        pedido=pedido,
        pasarela="nequi",
        referencia=f"BIOMA-{pedido.id}-{uuid.uuid4().hex[:8]}",
        message_id=message_id,
        telefono=telefono,
        monto=valor,
        moneda=pedido.moneda,
        intentos=pedido.pagos.count() + 1,
    )
    try:
        resultado = nequi.enviar_push(
            telefono, valor, pago.referencia, f"Pedido {pedido.id}", message_id=message_id
        )
    except nequi.NequiError as exc:
        pago.estado = Pago.Estado.ERROR
        pago.detalle = str(exc)[:255]
        pago.save(update_fields=["estado", "detalle", "actualizado_en"])
        logger.warning("No se pudo enviar el cobro %s: %s", pago.referencia, exc)
        raise
    pago.transaccion_id = resultado["transaction_id"]
    pago.save(update_fields=["transaccion_id", "actualizado_en"])
    return pago


def _cerrar(pk, estado, detalle=""):
    with transaction.atomic():
        pago = Pago.objects.select_for_update().get(pk=pk)
        if pago.estado != Pago.Estado.PENDIENTE:
            return pago
        pago.estado = estado
        pago.detalle = detalle[:255]
        pago.save(update_fields=["estado", "detalle", "actualizado_en"])
        if estado == Pago.Estado.APROBADO:
            pedido = Pedido.objects.select_for_update().get(pk=pago.pedido_id)
            if pedido.estado == Pedido.Estado.PENDIENTE_PAGO:
                pedido.estado = Pedido.Estado.CONFIRMADO
                pedido.referencia_pago = pago.referencia
                pedido.save(update_fields=["estado", "referencia_pago", "actualizado_en"])
        return pago


def sincronizar_pago(pago, forzar=False):
    pago.refresh_from_db()
    if pago.estado != Pago.Estado.PENDIENTE:
        return pago
    ahora = timezone.now()
    if pago.expirado(ahora):
        try:
            nequi.cancelar_push(pago.transaccion_id, pago.telefono)
        except nequi.NequiError:
            pass
        return _cerrar(pago.pk, Pago.Estado.EXPIRADO, "La notificacion de Nequi expiro sin respuesta.")
    if not forzar and pago.ultima_consulta and (ahora - pago.ultima_consulta).total_seconds() < INTERVALO_MIN_CONSULTA:
        return pago
    Pago.objects.filter(pk=pago.pk).update(ultima_consulta=ahora)
    try:
        estado = nequi.consultar_estado(pago.transaccion_id)
    except nequi.NequiError as exc:
        logger.warning("No se pudo consultar el cobro %s: %s", pago.referencia, exc)
        return pago
    if estado == nequi.APROBADO:
        return _cerrar(pago.pk, Pago.Estado.APROBADO, "Pago aprobado por el usuario en Nequi.")
    if estado == nequi.RECHAZADO:
        return _cerrar(pago.pk, Pago.Estado.RECHAZADO, "El usuario rechazo el pago en Nequi.")
    return pago


def cancelar_pago(pago):
    pago.refresh_from_db()
    if pago.estado != Pago.Estado.PENDIENTE:
        return pago
    if pago.transaccion_id:
        try:
            nequi.cancelar_push(pago.transaccion_id, pago.telefono)
        except nequi.NequiError as exc:
            logger.info("Cancelacion en Nequi no confirmada para %s: %s", pago.referencia, exc)
    return _cerrar(pago.pk, Pago.Estado.CANCELADO, "Cobro cancelado por el cliente.")


def reversar_pago(pago):
    pago.refresh_from_db()
    if pago.pasarela != "nequi" or pago.estado != Pago.Estado.APROBADO:
        raise ValueError("Solo se pueden reversar pagos de Nequi en estado Aprobado.")
    nequi.reversar(pago.telefono, monto_entero(pago.monto), pago.message_id)
    with transaction.atomic():
        pago = Pago.objects.select_for_update().get(pk=pago.pk)
        pago.estado = Pago.Estado.REVERSADO
        pago.detalle = "Pago reversado en Nequi."
        pago.save(update_fields=["estado", "detalle", "actualizado_en"])
        pedido = Pedido.objects.select_for_update().get(pk=pago.pedido_id)
        pedido.estado = Pedido.Estado.CANCELADO
        pedido.save(update_fields=["estado", "actualizado_en"])
    return pago