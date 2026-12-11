from django import forms
from django.contrib import admin
from .models import Edificio, Lectura, Medidor, Usuario


class UsuarioAdminForm(forms.ModelForm):
    password_plano = forms.CharField(
        label="Contraseña (bcrypt)",
        required=False,
        widget=forms.PasswordInput,
        help_text="Déjalo vacío al editar si no deseas cambiar la contraseña actual.",
    )

    class Meta:
        model = Usuario
        fields = ["nombre", "rol", "password_plano"]

    def clean_password_plano(self):
        pwd = self.cleaned_data.get("password_plano")
        if not self.instance.pk and not pwd:
            raise forms.ValidationError("Debes ingresar una contraseña para un usuario nuevo.")
        return pwd

    def save(self, commit=True):
        usuario = super().save(commit=False)
        pwd = self.cleaned_data.get("password_plano")
        if pwd:
            usuario.set_password(pwd)
        if commit:
            usuario.save()
        return usuario


@admin.register(Edificio)
class EdificioAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "direccion", "zona")
    search_fields = ("nombre", "direccion", "zona")


@admin.register(Medidor)
class MedidorAdmin(admin.ModelAdmin):
    list_display = ("id", "codigo", "edificio", "marca", "ubicacion", "fecha_instalacion", "limite_m3")
    list_filter = ("edificio", "marca")
    search_fields = ("codigo", "edificio__nombre", "ubicacion")


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    form = UsuarioAdminForm
    list_display = ("id", "nombre", "rol")
    list_filter = ("rol",)
    search_fields = ("nombre",)


@admin.register(Lectura)
class LecturaAdmin(admin.ModelAdmin):
    list_display = ("id", "medidor", "usuario", "fecha", "acumulado_m3", "consumo_m3", "limite_m3")
    list_filter = ("medidor__edificio", "medidor", "usuario")
    search_fields = ("medidor__codigo", "usuario__nombre")
    readonly_fields = ("consumo_m3",)
    def delete_queryset(self, request, queryset):
        for lectura in queryset.order_by("-fecha", "-id"):
            lectura.delete()