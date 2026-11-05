from django.urls import path
from django.views.generic import TemplateView
from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.home, name="home"),
    path("productos/", views.producto_lista, name="producto_lista"),
    path("productos/<slug:slug>/", views.producto_detalle, name="producto_detalle"),
    path("productos/<slug:slug>/resena/", views.crear_resena, name="crear_resena"),
    path("deseos/", views.lista_deseos, name="lista_deseos"),
    path("deseos/alternar/<int:producto_id>/", views.alternar_deseo, name="alternar_deseo"),
    
    # Rutas legales (Privacidad y Términos)
    path("legal/privacidad/", TemplateView.as_view(template_name="legal/privacidad.html"), name="privacidad"),
    path("legal/terminos/", TemplateView.as_view(template_name="legal/terminos.html"), name="terminos"),
]