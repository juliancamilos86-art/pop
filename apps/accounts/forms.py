from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class RegistroForm(UserCreationForm):
    email = forms.EmailField(required=True)
    telefono = forms.CharField(required=False, max_length=30)

    class Meta:
        model = User
        fields = ("username", "email", "telefono", "password1", "password2")


class PerfilForm(forms.ModelForm):
    class Meta:
        model = User
        fields = (
            "first_name", "last_name", "email", "telefono",
            "idioma_preferido", "moneda_preferida", "dos_factores_activo",
        )
