from django.contrib import admin

from apps.planos_da_plataforma.models import AssinaturaDaOrganizacao, PlanoDaKotasPay


@admin.register(PlanoDaKotasPay)
class PlanoDaKotasPayAdmin(admin.ModelAdmin):
    list_display = ("nome", "valor_mensal", "limite_de_associados", "ativo")


@admin.register(AssinaturaDaOrganizacao)
class AssinaturaDaOrganizacaoAdmin(admin.ModelAdmin):
    list_display = ("organizacao", "plano", "status", "valor_acordado", "inicio", "fim")
    list_filter = ("status", "plano")
