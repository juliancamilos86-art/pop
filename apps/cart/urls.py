from django.urls import path

from . import views

app_name = "cart"

urlpatterns = [
    path("", views.ver_carrito, name="ver_carrito"),
    path("agregar/<int:producto_id>/", views.agregar, name="agregar"),
    path("actualizar/<str:key>/", views.actualizar, name="actualizar"),
    path("eliminar/<str:key>/", views.eliminar, name="eliminar"),
]
