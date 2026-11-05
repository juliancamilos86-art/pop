import hmac
import json
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from apps.orders.models import Pedido

from . import nequi, services
from .models import Pago

logger = logging.getLogger("apps.payments")


def _pedido_del_usuario(request, pedido_id):
    return get_object_or_404(Pedido, id=pedido_id, usuario=request.user)


@login_required
def iniciar_pago(request, pedido_id):
    pedido = _pedido_del_usuario(request, pedido_id)
    if pedido.estado != Pedido.Estado.PENDIENTE_PAGO:
        return redirect("payments:confirmacion", pedido_id=pedido.id)
    contexto = {"pedido": pedido, "pago": None, "ultimo_pago": None, "error_config": ""}
    if not nequi.habilitado():
        contexto["error_config"] = "Los pagos con Nequi no estan disponibles por ahora. Intenta de nuevo mas tarde."
        return render(request, "orders/pago_nequi.html", contexto)
    if pedido.moneda != "COP":
        contexto["error_config"] = "Nequi solo admite pagos en pesos colombianos (COP)."
        return render(request, "orders/pago_nequi.html", contexto)
    if request.method == "POST":
        telefono = nequi.normalizar_telefono(request.POST.get("telefono", ""))
        if not telefono:
            messages.error(request, "Ingresa un celular Nequi valido de 10 digitos (ej. 3001234567).")
            return redirect("payments:iniciar", pedido_id=pedido.id)
        try:
            services.crear_cobro(pedido, telefono)
        except nequi.NequiError:
            messages.error(request, "No pudimos enviar la solicitud a Nequi. Verifica el numero e intenta de nuevo.")
        return redirect("payments:iniciar", pedido_id=pedido.id)
    pago = services.pago_vigente(pedido)
    if pago:
        contexto["pago"] = pago
        contexto["restante"] = max(0, int((pago.expira_en - timezone.now()).total_seconds()))
    else:
        pedido.refresh_from_db()
        if pedido.estado != Pedido.Estado.PENDIENTE_PAGO:
            return redirect("payments:confirmacion", pedido_id=pedido.id)
        contexto["ultimo_pago"] = pedido.pagos.filter(pasarela="nequi").exclude(
            estado=Pago.Estado.PENDIENTE
        ).order_by("-creado_en").first()
    return render(request, "orders/pago_nequi.html", contexto)


@login_required
@require_GET
def estado_pago(request, pedido_id):
    pedido = _pedido_del_usuario(request, pedido_id)
    pago = pedido.pagos.filter(pasarela="nequi").order_by("-creado_en").first()
    if pago is None:
        return JsonResponse({"estado": "NONE", "restante": 0})
    pago = services.sincronizar_pago(pago)
    restante = 0
    if pago.estado == Pago.Estado.PENDIENTE:
        restante = max(0, int((pago.expira_en - timezone.now()).total_seconds()))
    return JsonResponse({"estado": pago.estado, "restante": restante})


@login_required
@require_POST
def cancelar_pago(request, pedido_id):
    pedido = _pedido_del_usuario(request, pedido_id)
    for pago in pedido.pagos.filter(pasarela="nequi", estado=Pago.Estado.PENDIENTE):
        services.cancelar_pago(pago)
    return redirect("payments:iniciar", pedido_id=pedido.id)


@login_required
def confirmacion_pago(request, pedido_id):
    pedido = _pedido_del_usuario(request, pedido_id)
    return render(request, "orders/confirmacion_pago.html", {"pedido": pedido})


@csrf_exempt
@require_POST
def webhook_nequi(request, token):
    esperado = getattr(settings, "NEQUI_WEBHOOK_TOKEN", "")
    if not esperado or not hmac.compare_digest(token.encode(), esperado.encode()):
        raise Http404
    try:
        payload = json.loads(request.body or b"{}")
    except ValueError:
        return HttpResponse(status=400)
    if not isinstance(payload, dict):
        return HttpResponse(status=400)
    telefono = nequi.normalizar_telefono(str(payload.get("phoneNumber", "")))
    if telefono:
        for pago in Pago.objects.filter(pasarela="nequi", estado=Pago.Estado.PENDIENTE, telefono=telefono):
            services.sincronizar_pago(pago, forzar=True)
    return HttpResponse(status=200)