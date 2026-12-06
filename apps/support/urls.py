from django.urls import path

from . import views

app_name = "support"

urlpatterns = [
    path("chat/", views.chat_widget, name="chat"),
    path("chat/enviar/", views.enviar_mensaje, name="enviar_mensaje"),
    path("chat/escalar/", views.escalar_a_humano, name="escalar"),
    path("api/chat/", views.api_chat, name="api_chat"),
    path("api/estado/", views.api_estado, name="api_estado"),
    path("api/escalar/", views.api_escalar, name="api_escalar"),
]
