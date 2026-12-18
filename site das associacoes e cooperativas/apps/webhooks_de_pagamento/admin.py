from django.contrib import admin

from apps.webhooks_de_pagamento.models import EventoDePagamentoRecebido


@admin.register(EventoDePagamentoRecebido)
class EventoDePagamentoRecebidoAdmin(admin.ModelAdmin):
    list_display = ("gateway", "identificador_do_evento", "status", "recebido_em", "processado_em")
    list_filter = ("gateway", "status")
    readonly_fields = [campo.name for campo in EventoDePagamentoRecebido._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
