from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.home, name="home"),
    path("productos/", views.producto_lista, name="producto_lista"),
    path("buscar/sugerencias/", views.sugerencias, name="sugerencias"),
    path("productos/<slug:slug>/", views.producto_detalle, name="producto_detalle"),
    path("productos/<slug:slug>/resena/", views.crear_resena, name="crear_resena"),
    path("categorias/<slug:slug>/", views.categoria_detalle, name="categoria_detalle"),
    path("deseos/", views.lista_deseos, name="lista_deseos"),
    path("deseos/alternar/<int:producto_id>/", views.alternar_deseo, name="alternar_deseo"),
    # Rutas legales (usan la página editable del admin y, si no existe, la plantilla estática)
    path("legal/privacidad/", views.privacidad, name="privacidad"),
    path("legal/terminos/", views.terminos, name="terminos"),
]
