import json
import uuid
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from apps.orders.models import Pedido
from .models import Pago
from . import wompi


@login_required
def iniciar_pago(request, pedido_id):
    # RF-29/30/31: arma la transacción para el Widget de Wompi (tarjetas, PSE, Nequi)
    pedido = get_object_or_404(Pedido, id=pedido_id, usuario=request.user)
    pago, _ = Pago.objects.get_or_create(
        pedido=pedido,
        estado=Pago.Estado.PENDIENTE,
        defaults={
            "referencia": f"BIOMA-{pedido.id}-{uuid.uuid4().hex[:8]}",
            "monto": pedido.total,
            "moneda": pedido.moneda,
        },
    )
    contexto = wompi.datos_checkout_widget(pago)
    contexto["pedido"] = pedido
    return render(request, "orders/pago_wompi.html", contexto)


@csrf_exempt
def webhook_wompi(request):
    """
    Recibe eventos de Wompi (transaction.updated) para confirmar pagos de
    forma confiable (RF-32/33), sin depender solo del redirect del navegador.
    """
    if request.method != "POST":
        return HttpResponse(status=405)

    payload = json.loads(request.body or "{}")
    data = payload.get("data", {}).get("transaction", {})
    referencia = data.get("reference")
    estado = data.get("status")
    transaccion_id = data.get("id", "")

    if referencia:
        try:
            pago = Pago.objects.get(referencia=referencia)
            pago.transaccion_id = transaccion_id
            pago.estado = estado or pago.estado
            pago.metodo = data.get("payment_method_type", pago.metodo)
            pago.save()

            if estado == "APPROVED":
                pedido = pago.pedido
                pedido.estado = Pedido.Estado.CONFIRMADO
                pedido.referencia_pago = referencia
                pedido.save()
            elif estado in ("DECLINED", "ERROR"):
                pago.intentos += 1
                pago.save()
        except Pago.DoesNotExist:
            pass

    return HttpResponse(status=200)


@login_required
def confirmacion_pago(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id, usuario=request.user)
    return render(request, "orders/confirmacion_pago.html", {"pedido": pedido})
