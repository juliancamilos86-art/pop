import json
import re
import time

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from apps.catalog.models import Producto
from apps.storefront import contacto

from . import knowledge as K
from . import llm
from .engine import Micelio, Respuesta
from .models import Conversacion, Mensaje

MAX_LARGO = 500
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _limpiar(texto):
    return _CONTROL.sub("", str(texto or "")).strip()[:MAX_LARGO]


def _conversacion(request, crear=True):
    conv_id = request.session.get("conversacion_id")
    conv = Conversacion.objects.filter(id=conv_id, tenant=request.tenant).first() if conv_id else None
    if conv is None and crear:
        conv = Conversacion.objects.create(
            tenant=request.tenant, usuario=request.user if request.user.is_authenticated else None,
        )
        request.session["conversacion_id"] = conv.id
    if conv and conv.usuario_id is None and request.user.is_authenticated:
        conv.usuario = request.user
        conv.save(update_fields=["usuario"])
    return conv


def _limitado(request):
    """Máximo BOT_MAX_MENSAJES_POR_MINUTO por sesión (o por IP si aún no hay sesión)."""
    if not request.session.session_key:
        request.session.save()
    clave = f"bot:rl:{request.session.session_key}:{int(time.time() // 60)}"
    cache.add(clave, 0, 70)
    try:
        return cache.incr(clave) > settings.BOT_MAX_MENSAJES_POR_MINUTO
    except ValueError:
        return False


def _serializar(m):
    return {"id": m.id, "origen": m.origen, "texto": m.texto, "meta": m.meta or {}, "creado": m.creado_en.isoformat()}


def _guardar_bot(conv, r):
    return Mensaje.objects.create(
        conversacion=conv, origen=Mensaje.Origen.BOT, texto=r.texto,
        meta={"tarjetas": r.tarjetas, "sugerencias": r.sugerencias, "accion": r.accion},
    )


def _responder(request, conv, texto):
    """Genera la respuesta de Micelio (reglas y, si está habilitado, modelo de lenguaje)."""
    ctx = request.session.get("micelio_ctx") or {}
    motor = Micelio(request.tenant, request.user, ctx)
    r = motor.responder(texto)
    if r.intencion == "desconocido" and llm.habilitado():
        catalogo = "; ".join(
            f"{n} ${int(p)}" for n, p in Producto.objects.filter(tenant=request.tenant, activo=True).values_list("nombre", "precio")[:30]
        )
        # Los 12 mensajes más recientes en orden cronológico, sin repetir el que se envía aparte al modelo.
        recientes = list(conv.mensajes.exclude(origen=Mensaje.Origen.AGENTE).order_by("-id").values_list("origen", "texto")[:12])[::-1]
        historial = recientes[:-1] if recientes and recientes[-1] == (Mensaje.Origen.USUARIO, texto) else recientes
        extra = llm.consultar(texto, request.tenant.nombre, catalogo, historial)
        if extra:
            r = Respuesta(extra, sugerencias=K.SUGERENCIAS_INICIALES, accion=r.accion, intencion="llm", confianza=0.5)
    request.session["micelio_ctx"] = ctx
    return r


def _url_whatsapp_resumen(request, conv):
    ultimos = list(conv.mensajes.filter(origen=Mensaje.Origen.USUARIO).values_list("texto", flat=True)[:3])
    resumen = " | ".join(t[:100] for t in ultimos) or "necesito ayuda"
    nombre = request.tenant.nombre
    return contacto.url_whatsapp(
        contacto.whatsapp_de(request.tenant), f"Hola {nombre}, vengo del chat con Micelio. Mi consulta: {resumen}"
    )


# ----------------------------------------------------------------------------- API JSON
@require_POST
def api_chat(request):
    """Mensaje del cliente -> respuesta de Micelio. Protegido con CSRF (el widget envía X-CSRFToken)."""
    if not getattr(request, "tenant", None):
        return JsonResponse({"error": "Tienda no disponible."}, status=404)
    try:
        datos = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"error": "Solicitud inválida."}, status=400)
    texto = _limpiar(datos.get("mensaje") if isinstance(datos, dict) else "")
    if not texto:
        return JsonResponse({"error": "Escribe un mensaje."}, status=400)
    if _limitado(request):
        return JsonResponse({"error": "Estás escribiendo muy rápido. Espera unos segundos e inténtalo de nuevo."}, status=429)

    conv = _conversacion(request)
    Mensaje.objects.create(conversacion=conv, origen=Mensaje.Origen.USUARIO, texto=texto)
    conv.save(update_fields=["actualizado_en"])

    if conv.escalada_a_humano:
        aviso = "Tu caso ya está con una persona del equipo. Te responderá aquí mismo; también puedes escribirnos por WhatsApp."
        return JsonResponse({
            "ok": True, "respuesta": aviso, "tarjetas": [], "sugerencias": [], "escalada": True,
            "accion": {"tipo": "whatsapp", "url": _url_whatsapp_resumen(request, conv), "etiqueta": "Escribir por WhatsApp"}
            if contacto.whatsapp_de(request.tenant) else None,
        })

    r = _responder(request, conv, texto)
    msg = _guardar_bot(conv, r)
    return JsonResponse({"ok": True, "id": msg.id, "escalada": False, **r.a_dict(), "respuesta": r.texto})


@require_GET
def api_estado(request):
    """Historial de la conversación (y mensajes nuevos de un agente humano con ?despues=<id>)."""
    conv = _conversacion(request, crear=False) if getattr(request, "tenant", None) else None
    if conv is None:
        return JsonResponse({"mensajes": [], "escalada": False})
    try:
        despues = int(request.GET.get("despues", 0))
    except ValueError:
        despues = 0
    mensajes = conv.mensajes.filter(id__gt=despues).order_by("id")[:100]
    return JsonResponse({"mensajes": [_serializar(m) for m in mensajes], "escalada": conv.escalada_a_humano})


@require_POST
def api_escalar(request):
    if not getattr(request, "tenant", None):
        return JsonResponse({"error": "Tienda no disponible."}, status=404)
    conv = _conversacion(request)
    if not conv.escalada_a_humano:
        conv.escalada_a_humano = True
        conv.save(update_fields=["escalada_a_humano", "actualizado_en"])
        Mensaje.objects.create(
            conversacion=conv, origen=Mensaje.Origen.BOT,
            texto="Listo, pasé tu caso a una persona del equipo. Te responderá aquí lo antes posible. "
                  "Si es urgente, también puedes escribirnos por WhatsApp.",
        )
    url = _url_whatsapp_resumen(request, conv)
    return JsonResponse({"ok": True, "escalada": True, "whatsapp_url": url})


# ----------------------------------------------------------------------------- páginas HTML (sin JavaScript)
def chat_widget(request):
    conv = _conversacion(request)
    return render(request, "support/chat.html", {"conversacion": conv, "mensajes": conv.mensajes.all()})


@require_POST
def enviar_mensaje(request):
    conv = get_object_or_404(Conversacion, id=request.session.get("conversacion_id"), tenant=request.tenant)
    texto = _limpiar(request.POST.get("texto"))
    if texto and not _limitado(request):
        Mensaje.objects.create(conversacion=conv, origen=Mensaje.Origen.USUARIO, texto=texto)
        if not conv.escalada_a_humano:
            _guardar_bot(conv, _responder(request, conv, texto))
    return redirect("support:chat")


@require_POST
def escalar_a_humano(request):
    conv = get_object_or_404(Conversacion, id=request.session.get("conversacion_id"), tenant=request.tenant)
    if not conv.escalada_a_humano:
        conv.escalada_a_humano = True
        conv.save(update_fields=["escalada_a_humano", "actualizado_en"])
        Mensaje.objects.create(
            conversacion=conv, origen=Mensaje.Origen.BOT,
            texto="Un agente de soporte revisará tu caso y te responderá aquí lo antes posible.",
        )
    return redirect("support:chat")
