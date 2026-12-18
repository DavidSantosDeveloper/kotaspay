from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.helpers import ActionForm
from django.utils import timezone
from django.utils.html import format_html
from image_cropping import ImageCroppingMixin

from apps.organizacoes.ciclo_de_vida import TransicaoDeStatusInvalidaErro
from apps.organizacoes.models import (
    BeneficioDaOrganizacao,
    Dominio,
    EtapaDeProvisionamento,
    HistoricoDeStatusDaOrganizacao,
    Organizacao,
    ValorDaOrganizacao,
)
from apps.organizacoes.servicos.ativacao import AtivacaoNaoPermitidaErro, iniciar_ativacao
from apps.organizacoes.servicos.cadastro import cadastrar_organizacao
from apps.organizacoes.servicos.status import alterar_status_da_organizacao
from apps.organizacoes.tipos import StatusDaOrganizacao, TipoDeOrganizacao


class FormularioDeAcaoComMotivo(ActionForm):
    motivo = forms.CharField(required=False, label="Motivo (obrigatório nas ações de status)")


class FormularioDeNovaOrganizacao(forms.ModelForm):
    """Cadastro pelo admin passa pelo serviço `cadastrar_organizacao` (nunca grava direto)."""

    class Meta:
        model = Organizacao
        fields = ["nome", "tipo", "nome_do_gestor_inicial", "email_do_gestor_inicial"]

    def clean_tipo(self):
        tipo = self.cleaned_data["tipo"]
        if tipo not in (TipoDeOrganizacao.ASSOCIACAO, TipoDeOrganizacao.COOPERATIVA):
            raise forms.ValidationError("Escolha associação ou cooperativa.")
        return tipo


class EtapaInline(admin.TabularInline):
    model = EtapaDeProvisionamento
    extra = 0
    can_delete = False
    fields = ("fase", "ordem", "codigo", "status", "tentativas", "iniciada_em", "finalizada_em", "erro")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class HistoricoInline(admin.TabularInline):
    model = HistoricoDeStatusDaOrganizacao
    extra = 0
    can_delete = False
    fields = ("ocorrido_em", "status_anterior", "status_novo", "motivo", "responsavel")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class DominioInline(admin.TabularInline):
    model = Dominio
    extra = 0


class BeneficioDaOrganizacaoInline(admin.StackedInline):
    model = BeneficioDaOrganizacao
    extra = 1
    fields = ("ordem", "titulo", "descricao")
    classes = ("collapse",)
    verbose_name = "benefício"
    verbose_name_plural = "Benefícios da página pública (múltiplos itens)"


class ValorDaOrganizacaoInline(admin.StackedInline):
    model = ValorDaOrganizacao
    extra = 1
    fields = ("ordem", "titulo", "descricao")
    classes = ("collapse",)
    verbose_name = "valor"
    verbose_name_plural = "Valores da página pública (múltiplos itens)"


class FormularioDeOrganizacao(forms.ModelForm):
    class Meta:
        model = Organizacao
        fields = "__all__"


@admin.register(Organizacao)
class OrganizacaoAdmin(ImageCroppingMixin, admin.ModelAdmin):
    form = FormularioDeOrganizacao
    action_form = FormularioDeAcaoComMotivo
    list_display = ("nome", "tipo", "status", "progresso_das_etapas", "acesso_por_caminho", "schema_name", "demonstracao_expira_em", "criada_em")
    list_filter = ("tipo", "status", "eh_canario")
    search_fields = ("nome", "schema_name", "subdominio")
    readonly_fields = ("schema_name", "acesso_por_caminho", "status", "status_atualizado_em", "ambiente_atual_e_de_demonstracao", "criada_em")
    inlines = [ValorDaOrganizacaoInline, BeneficioDaOrganizacaoInline, DominioInline, EtapaInline, HistoricoInline]
    actions = ["retomar_provisionamento", "confirmar_contrato_e_iniciar_ativacao", "suspender", "reativar"]

    fieldsets = (
        (None, {
            "fields": ("nome", "subdominio", "acesso_por_caminho", "tipo", "status", "ambiente_atual_e_de_demonstracao", "eh_canario")
        }),
        ("Identidade Visual", {
            "fields": ("logo", "cropping", "cor_primaria", "cor_fundo_hero"),
            "description": "Após fazer o upload da logo, salve o registro para que a ferramenta de recorte apareça abaixo do campo 'logo'."
        }),
        ("Conteúdo Institucional", {
            "fields": ("descricao_curta", "missao", "visao")
        }),
        ("Dados Legais e Contato", {
            "fields": ("razao_social", "cnpj", "endereco", "email_contato")
        }),
        ("Gestão e Prazos", {
            "fields": ("nome_do_gestor_inicial", "email_do_gestor_inicial", "demonstracao_expira_em", "contrato_confirmado_em", "criada_em")
        }),
        ("Sistema (Avançado)", {
            "fields": ("schema_name", "status_atualizado_em"),
            "classes": ("collapse",)
        }),
    )

    class Media:
        js = ("js/admin_ordem_inline.js",)

    fieldsets = (
        (None, {
            "fields": ("nome", "tipo", "subdominio", "status", "status_atualizado_em", "criada_em")
        }),
        ("Identidade Visual", {
            "fields": ("logo", "cropping", "cor_primaria", "cor_fundo_hero")
        }),
        ("Dados Legais", {
            "fields": ("razao_social", "cnpj", "endereco", "email_contato")
        }),
        ("Configurações e Ciclo de Vida", {
            "fields": ("eh_canario", "usa_modulo_de_cooperativa", "ambiente_atual_e_de_demonstracao", "demonstracao_expira_em", "contrato_confirmado_em")
        }),
        ("Conteúdo da Página Pública", {
            "fields": ("descricao_curta", "missao", "visao", "email_de_interesse"),
            "description": "Textos específicos desta organização exibidos na página pública. Campos vazios usam o texto padrão da plataforma. Os valores e benefícios (título e descrição) são gerenciados logo abaixo.",
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        return self.readonly_fields if obj else ()

    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return (
                (None, {
                    "fields": ("nome", "tipo", "nome_do_gestor_inicial", "email_do_gestor_inicial")
                }),
            )
        return super().get_fieldsets(request, obj)

    def get_inlines(self, request, obj):
        return self.inlines if obj else []

    def get_queryset(self, request):
        return super().get_queryset(request).exclude(tipo=TipoDeOrganizacao.PLATAFORMA)

    def get_form(self, request, obj=None, **kwargs):
        if obj is None:
            kwargs["form"] = FormularioDeNovaOrganizacao
        return super().get_form(request, obj, **kwargs)

    def save_model(self, request, obj, form, change):
        if change:
            super().save_model(request, obj, form, change)
            return
        cadastrado = cadastrar_organizacao(
            nome=form.cleaned_data["nome"], tipo=form.cleaned_data["tipo"],
            nome_do_gestor=form.cleaned_data["nome_do_gestor_inicial"],
            email_do_gestor=form.cleaned_data["email_do_gestor_inicial"], responsavel=request.user,
        )
        obj.pk = cadastrado.pk  # o admin redireciona para o registro criado

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Acesso por caminho")
    def acesso_por_caminho(self, obj):
        if not obj or not obj.subdominio:
            return "—"
        prefixo = settings.PLATFORM_SCRIPT_PREFIX
        caminho = f"{prefixo}/org/{obj.subdominio}/"
        return format_html('<a href="{0}" target="_blank" rel="noopener">{0}</a>', caminho)

    @admin.display(description="Etapas")
    def progresso_das_etapas(self, obj):
        etapas = list(obj.etapas.all())
        concluidas = sum(1 for etapa in etapas if etapa.status == "concluida")
        falhas = sum(1 for etapa in etapas if etapa.status == "falhou")
        return f"{concluidas}/{len(etapas)}" + (f" ({falhas} com falha)" if falhas else "")

    def _alterar_status(self, request, queryset, novo_status):
        motivo = (request.POST.get("motivo") or "").strip()
        if not motivo:
            self.message_user(request, "Informe o motivo antes de executar a ação.", messages.ERROR)
            return
        for organizacao in queryset:
            try:
                alterar_status_da_organizacao(organizacao, novo_status, motivo, request.user)
            except TransicaoDeStatusInvalidaErro as erro:
                self.message_user(request, f"{organizacao}: {erro}", messages.ERROR)

    @admin.action(description="Retomar provisionamento (organizações com falha)")
    def retomar_provisionamento(self, request, queryset):
        from apps.organizacoes.tarefas import provisionar_organizacao

        for organizacao in queryset.filter(status=StatusDaOrganizacao.FALHA_NO_PROVISIONAMENTO):
            provisionar_organizacao.delay(organizacao.pk)

    @admin.action(description="Confirmar contrato e iniciar ativação (descarta o ambiente de demonstração)")
    def confirmar_contrato_e_iniciar_ativacao(self, request, queryset):
        from apps.organizacoes.tarefas import ativar_organizacao

        for organizacao in queryset:
            try:
                if organizacao.contrato_confirmado_em is None:
                    Organizacao.objects.filter(pk=organizacao.pk).update(contrato_confirmado_em=timezone.now())
                iniciar_ativacao(organizacao, request.user)
                ativar_organizacao.delay(organizacao.pk)
            except (AtivacaoNaoPermitidaErro, TransicaoDeStatusInvalidaErro) as erro:
                self.message_user(request, f"{organizacao}: {erro}", messages.ERROR)

    @admin.action(description="Suspender (exige motivo)")
    def suspender(self, request, queryset):
        self._alterar_status(request, queryset, StatusDaOrganizacao.SUSPENSA)

    @admin.action(description="Reativar (exige motivo)")
    def reativar(self, request, queryset):
        self._alterar_status(request, queryset, StatusDaOrganizacao.ATIVA)
