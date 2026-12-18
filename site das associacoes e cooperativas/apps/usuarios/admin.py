from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.acessos.models import VinculoComOrganizacao
from apps.usuarios.models import Usuario


class VinculoInline(admin.TabularInline):
    model = VinculoComOrganizacao
    extra = 0


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    inlines = [VinculoInline]
