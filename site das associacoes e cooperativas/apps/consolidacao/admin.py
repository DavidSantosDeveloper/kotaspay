from django.contrib import admin

from apps.consolidacao.models import ColetaDoResumo, ResumoFinanceiroDiario


class SomenteLeituraAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ResumoFinanceiroDiario)
class ResumoFinanceiroDiarioAdmin(SomenteLeituraAdmin):
    list_display = ("organizacao", "tipo_de_organizacao", "data", "total_recebido", "total_em_aberto",
                    "quantidade_de_associados_inadimplentes")
    list_filter = ("tipo_de_organizacao", "data")


@admin.register(ColetaDoResumo)
class ColetaDoResumoAdmin(SomenteLeituraAdmin):
    list_display = ("organizacao", "data", "status", "iniciada_em")
    list_filter = ("status", "data")
