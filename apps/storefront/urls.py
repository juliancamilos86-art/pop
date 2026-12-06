from django.urls import path

from . import views

app_name = "storefront"

urlpatterns = [
    path("p/<slug:slug>/", views.pagina, name="pagina"),
    path("boletin/", views.newsletter_subscribe, name="newsletter"),
    path("ubicacion/", views.ubicacion, name="ubicacion"),
    path("mapa-del-sitio/", views.mapa_del_sitio, name="mapa"),
    path("robots.txt", views.robots_txt, name="robots"),
    path("sitemap.xml", views.sitemap_xml, name="sitemap"),
]
