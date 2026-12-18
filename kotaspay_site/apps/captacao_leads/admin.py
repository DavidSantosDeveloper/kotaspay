from django.contrib import admin

from apps.captacao_leads.models import (
    ContatoComercial,
    PedidoDeSuporte,
    PedidoDeSuporteAnexo,
)


@admin.register(ContatoComercial)
class ContatoComercialAdmin(admin.ModelAdmin):
    list_display = ("nome_completo", "nome_da_organizacao", "objetivo_do_contato", "criado_em")
    list_filter = ("tipo_de_organizacao", "objetivo_do_contato", "faixa_de_associados")
    search_fields = ("nome_completo", "email", "nome_da_organizacao")
    readonly_fields = ("criado_em", "aceitou_a_politica_em")


class PedidoDeSuporteAnexoInline(admin.TabularInline):
    model = PedidoDeSuporteAnexo
    extra = 0
    readonly_fields = ("arquivo", "criado_em")


@admin.register(PedidoDeSuporte)
class PedidoDeSuporteAdmin(admin.ModelAdmin):
    list_display = ("assunto", "nome_completo", "email", "criado_em")
    search_fields = ("assunto", "nome_completo", "email", "mensagem")
    readonly_fields = ("criado_em", "aceitou_a_politica_em")
    inlines = [PedidoDeSuporteAnexoInline]
