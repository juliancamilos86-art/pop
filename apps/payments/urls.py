from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    path("iniciar/<int:pedido_id>/", views.iniciar_pago, name="iniciar"),
    path("confirmacion/<int:pedido_id>/", views.confirmacion_pago, name="confirmacion"),
    path("webhook/wompi/", views.webhook_wompi, name="webhook_wompi"),
]
