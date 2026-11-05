from django import forms
from .models import Resena


class ResenaForm(forms.ModelForm):
    class Meta:
        model = Resena
        fields = ["puntuacion", "comentario", "foto"]
        widgets = {
            "puntuacion": forms.Select(choices=[(i, "★" * i) for i in range(1, 6)]),
            "comentario": forms.Textarea(attrs={"rows": 3, "placeholder": "Cuéntanos tu experiencia..."}),
        }

    def clean_puntuacion(self):
        p = self.cleaned_data["puntuacion"]
        if p < 1 or p > 5:
            raise forms.ValidationError("La calificación debe estar entre 1 y 5 estrellas.")
        return p