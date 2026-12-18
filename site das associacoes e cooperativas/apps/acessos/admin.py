from django.contrib import admin

from apps.acessos.models import VinculoComOrganizacao


@admin.register(VinculoComOrganizacao)
class VinculoComOrganizacaoAdmin(admin.ModelAdmin):
    list_display = ("usuario", "organizacao", "papel", "ativo")
    list_filter = ("papel", "ativo")
    search_fields = ("usuario__username", "usuario__email", "organizacao__nome")
