from django.urls import path
from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.home, name="home"),
    path("productos/", views.producto_lista, name="producto_lista"),
    path("productos/<slug:slug>/", views.producto_detalle, name="producto_detalle"),
    path("deseos/", views.lista_deseos, name="lista_deseos"),
    path("deseos/alternar/<int:producto_id>/", views.alternar_deseo, name="alternar_deseo"),
]
