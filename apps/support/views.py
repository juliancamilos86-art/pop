from django.shortcuts import render, redirect, get_object_or_404
from .services import obtener_respuesta_ia
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from .models import Conversacion, Mensaje
from . import bot


def chat_widget(request):
    conv_id = request.session.get("conversacion_id")
    conversacion = Conversacion.objects.filter(id=conv_id, tenant=request.tenant).first() if conv_id else None
    if not conversacion:
        conversacion = Conversacion.objects.create(
            tenant=request.tenant,
            usuario=request.user if request.user.is_authenticated else None,
        )
        request.session["conversacion_id"] = conversacion.id
    mensajes = conversacion.mensajes.all()
    return render(request, "support/chat.html", {"conversacion": conversacion, "mensajes": mensajes})


@require_POST
def enviar_mensaje(request):
    conv_id = request.session.get("conversacion_id")
    conversacion = get_object_or_404(Conversacion, id=conv_id, tenant=request.tenant)
    texto = request.POST.get("texto", "").strip()
    if texto:
        Mensaje.objects.create(conversacion=conversacion, origen=Mensaje.Origen.USUARIO, texto=texto)
        if not conversacion.escalada_a_humano:
            respuesta = obtener_respuesta_ia(texto, request.tenant)
            Mensaje.objects.create(conversacion=conversacion, origen=Mensaje.Origen.BOT, texto=respuesta)
    return redirect("support:chat")


@require_POST
def escalar_a_humano(request):
    conv_id = request.session.get("conversacion_id")
    conversacion = get_object_or_404(Conversacion, id=conv_id, tenant=request.tenant)
    conversacion.escalada_a_humano = True
    conversacion.save()
    Mensaje.objects.create(
        conversacion=conversacion, origen=Mensaje.Origen.BOT,
        texto="Un agente de soporte revisará tu caso y te responderá aquí lo antes posible.",
    )
    return redirect("support:chat")

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .services import obtener_respuesta_ia
import json

@csrf_exempt
def api_chat(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            mensaje = data.get("mensaje", "")
            if mensaje:
                respuesta = obtener_respuesta_ia(mensaje, request.tenant)
                return JsonResponse({"respuesta": respuesta})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Método no permitido"}, status=405)