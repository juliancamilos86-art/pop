from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("registro/", views.registro, name="registro"),
    path("login/", views.BiomaLoginView.as_view(), name="login"),
    path("logout/", views.BiomaLogoutView.as_view(), name="logout"),
    path("perfil/", views.perfil, name="perfil"),
    path("verificar/", views.verificar_2fa_view, name="verificar_2fa"),
    path("eliminar/", views.eliminar_cuenta, name="eliminar_cuenta"),
]
