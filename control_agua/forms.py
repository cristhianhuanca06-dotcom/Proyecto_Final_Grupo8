from django import forms
from .models import Edificio, Lectura, Medidor, Usuario


class EdificioForm(forms.ModelForm):
    class Meta:
        model = Edificio
        fields = ["nombre", "direccion", "zona"]


class MedidorForm(forms.ModelForm):
    class Meta:
        model = Medidor
        fields = ["edificio", "codigo", "marca", "ubicacion", "fecha_instalacion", "limite_m3"]
        widgets = {
            "fecha_instalacion": forms.DateInput(attrs={"type": "date"}),
        }


class LecturaForm(forms.ModelForm):
    class Meta:
        model = Lectura
        fields = ["medidor", "usuario", "fecha", "acumulado_m3", "limite_m3"]
        widgets = {
            "fecha": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["limite_m3"].required = False


class UsuarioRegistroForm(forms.ModelForm):
    password_plano = forms.CharField(label="Contraseña", widget=forms.PasswordInput)

    class Meta:
        model = Usuario
        fields = ["nombre", "rol", "password_plano"]

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.set_password(self.cleaned_data["password_plano"])
        if commit:
            usuario.save()
        return usuario