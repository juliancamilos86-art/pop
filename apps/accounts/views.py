import random
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.mail import send_mail
from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import RegistroForm, PerfilForm


class BiomaLoginView(LoginView):
    """Login normal; si el usuario activó 2FA (RF-06), se completa en /cuenta/verificar/."""
    template_name = "registration/login.html"

    def form_valid(self, form):
        user = form.get_user()
        if user.dos_factores_activo:
            codigo = f"{random.randint(0, 999999):06d}"
            self.request.session["2fa_user_id"] = user.id
            self.request.session["2fa_codigo"] = codigo
            send_mail(
                subject="Tu código de verificación BIOMA",
                message=f"Tu código de acceso es: {codigo} (válido por 10 minutos).",
                from_email=None,
                recipient_list=[user.email],
                fail_silently=True,
            )
            return redirect("accounts:verificar_2fa")
        return super().form_valid(form)


def verificar_2fa_view(request):
    user_id = request.session.get("2fa_user_id")
    if not user_id:
        return redirect("accounts:login")
    if request.method == "POST":
        codigo = request.POST.get("codigo", "")
        if codigo == request.session.get("2fa_codigo"):
            from .models import User
            user = User.objects.get(id=user_id)
            login(request, user)
            del request.session["2fa_user_id"]
            del request.session["2fa_codigo"]
            messages.success(request, "Verificación exitosa.")
            return redirect("catalog:home")
        messages.error(request, "Código incorrecto.")
    return render(request, "registration/verificar_2fa.html")


@login_required
def eliminar_cuenta(request):
    """RF-07: el usuario puede eliminar su cuenta (se anonimiza, no se borra el historial de pedidos)."""
    if request.method == "POST":
        password = request.POST.get("password", "")
        user = authenticate(request, username=request.user.username, password=password)
        if user is None:
            messages.error(request, "Contraseña incorrecta.")
            return redirect("accounts:eliminar_cuenta")
        user.is_active = False
        user.email = f"eliminado-{user.id}@bioma.local"
        user.first_name = ""
        user.last_name = ""
        user.telefono = ""
        user.set_unusable_password()
        user.save()
        logout(request)
        messages.success(request, "Tu cuenta fue eliminada.")
        return redirect("catalog:home")
    return render(request, "registration/eliminar_cuenta.html")


class BiomaLogoutView(LogoutView):
    next_page = "catalog:home"


def registro(request):
    # RF-01: registro con nombre, correo, teléfono y contraseña
    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.tenant = getattr(request, "tenant", None)
            user.save()
            login(request, user)
            messages.success(request, "Cuenta creada correctamente. ¡Bienvenido a BIOMA!")
            return redirect("catalog:home")
    else:
        form = RegistroForm()
    return render(request, "registration/registro.html", {"form": form})


@login_required
def perfil(request):
    # RF-04: gestión de perfil
    if request.method == "POST":
        form = PerfilForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Perfil actualizado.")
            return redirect("accounts:perfil")
    else:
        form = PerfilForm(instance=request.user)
    return render(request, "registration/perfil.html", {"form": form})
