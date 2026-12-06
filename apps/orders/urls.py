from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("mis-pedidos/", views.mis_pedidos, name="mis_pedidos"),
    path("<int:pedido_id>/", views.detalle_pedido, name="detalle_pedido"),
    path("<int:pedido_id>/confirmacion/", views.confirmacion, name="confirmacion"),
    path("admin/reporte-ventas/", views.reporte_ventas, name="reporte_ventas"),
]
