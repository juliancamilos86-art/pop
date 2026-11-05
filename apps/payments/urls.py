from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("iniciar/<int:pedido_id>/", views.iniciar_pago, name="iniciar"),
    path("estado/<int:pedido_id>/", views.estado_pago, name="estado"),
    path("cancelar/<int:pedido_id>/", views.cancelar_pago, name="cancelar"),
    path("confirmacion/<int:pedido_id>/", views.confirmacion_pago, name="confirmacion"),
    path("webhook/nequi/<str:token>/", views.webhook_nequi, name="webhook_nequi"),
]