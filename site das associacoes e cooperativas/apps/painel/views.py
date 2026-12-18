from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import transaction
from django.db.models import Count, ProtectedError, Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, TemplateView, UpdateView

from apps.acessos.models import PapelNaOrganizacao, VinculoComOrganizacao
from apps.associados.models import Associado
from apps.contribuicoes.models import (
    Contribuicao,
    PlanoDeContribuicao,
    StatusDaContribuicao,
    TipoDeRegra,
)
from apps.financeiro.models import LancamentoFinanceiro, NaturezaDoLancamento
from apps.financeiro.servicos import calcular_saldo
from apps.painel.forms import FormularioDeAssociado, FormularioDePlanoDeContribuicao
from apps.pagamentos.models import Transacao, StatusDaTransacao


def _usuario_pode_gerenciar(usuario, organizacao) -> bool:
    """Retorna True apenas para superusuário (admin geral) ou gestor ativo da organização."""
    if not usuario or not usuario.is_authenticated:
        return False
    if usuario.is_superuser:
        return True
    if not organizacao:
        return False
    return VinculoComOrganizacao.objects.filter(
        usuario=usuario,
        organizacao=organizacao,
        papel=PapelNaOrganizacao.GESTOR,
        ativo=True,
    ).exists()


class PaginaPublicaDaOrganizacaoView(TemplateView):
    """
    Página institucional pública da organização.

    Adapta linguagem e rótulos conforme o tipo de organização
    (associação, cooperativa…) para que cada tenant tenha uma
    identidade própria na página pública.
    """

    template_name = "painel/pagina_publica.html"

    # ── Mapa de rótulos por tipo de organização ──────────────────────
    _ROTULOS = {
        "associacao": {
            "entidade":              "Associação",
            "artigo":                "a",
            "tipo_badge":            "Portal da Transparência",
            "membro":                "Associados",
            "membro_singular":       "Associado",
            "contribuicao":          "Contribuição",
            "adesao":                "Participação",
            "verbo_aderir":          "fazer parte",
            "cta_primario":          "Unir-se à causa",
        },
        "cooperativa": {
            "entidade":              "Cooperativa",
            "artigo":                "a",
            "tipo_badge":            "Portal do Cooperativismo",
            "membro":                "Cooperados",
            "membro_singular":       "Cooperado",
            "contribuicao":          "Quota-parte",
            "adesao":                "Cooperação",
            "verbo_aderir":          "ingressar na cooperativa",
            "cta_primario":          "Participar agora",
        },
        "sindicato": {
            "entidade":              "Sindicato",
            "artigo":                "o",
            "tipo_badge":            "Portal de Transparência",
            "membro":                "Filiados",
            "membro_singular":       "Filiado",
            "contribuicao":          "Contribuição sindical",
            "adesao":                "Filiação",
            "verbo_aderir":          "fortalecer o movimento",
            "cta_primario":          "Filiar-se agora",
        },
    }
    _ROTULOS_PADRAO = _ROTULOS["associacao"]

    def _rotulos_da_organizacao(self, organizacao):
        """Retorna o dict de rótulos adequado ao tipo do tenant."""
        tipo = getattr(organizacao, "tipo", "associacao") or "associacao"
        return self._ROTULOS.get(tipo, self._ROTULOS_PADRAO)

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)

        organizacao = getattr(getattr(self, "request", None), "tenant", None)
        rot = self._rotulos_da_organizacao(organizacao)

        planos = PlanoDeContribuicao.objects.filter(
            ativo=True,
            tipo_de_regra=TipoDeRegra.MENSALIDADE_FIXA,
        ).annotate(
            membros_vinculados=Count(
                "contribuicoes__associado",
                filter=Q(contribuicoes__associado__ativo=True),
                distinct=True,
            )
        )

        # Contagens públicas anônimas (prova social)
        total_membros_ativos = Associado.objects.filter(ativo=True).count()
        total_planos_ativos = planos.count()
        beneficios_organizacao = (
            organizacao.beneficios.all()
            if organizacao and getattr(organizacao, "pk", None)
            else []
        )
        valores_organizacao = (
            organizacao.valores.all()
            if organizacao and getattr(organizacao, "pk", None)
            else []
        )

        contexto.update({
            # planos, benefícios e valores
            "planos": planos,
            "beneficios_organizacao": beneficios_organizacao,
            "valores_organizacao": valores_organizacao,
            # contagens
            "total_membros_ativos": total_membros_ativos,
            "total_planos_ativos": total_planos_ativos,
            # rótulos por tipo de organização
            "rotulo_entidade":        rot["entidade"],
            "rotulo_artigo":          rot["artigo"],
            "rotulo_tipo_badge":      rot["tipo_badge"],
            "rotulo_membro":          rot["membro"],
            "rotulo_membro_singular": rot["membro_singular"],
            "rotulo_contribuicao":    rot["contribuicao"],
            "rotulo_adesao":          rot["adesao"],
            "rotulo_verbo_aderir":    rot["verbo_aderir"],
            "rotulo_cta_primario":    rot["cta_primario"],
        })
        return contexto


class PaginaInicialDoPainelView(LoginRequiredMixin, TemplateView):
    """
    Painel de gestão da organização.

    Modelo KotasPay: cobrar → controlar → prever → decidir.
    Exibe os indicadores que um gestor ou tesoureiro precisa para tomar
    decisões financeiras e operacionais no dia a dia.
    """

    template_name = "painel/inicio.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        hoje = timezone.localdate()
        competencia_atual = hoje.replace(day=1)
        ZERO = Decimal("0.00")

        organizacao = getattr(getattr(self, "request", None), "tenant", None)
        eh_cooperativa = organizacao and getattr(organizacao, "tipo", "") == "cooperativa"
        rotulo_membro = "Cooperados" if eh_cooperativa else "Associados"
        rotulo_membro_singular = "Cooperado" if eh_cooperativa else "Associado"
        rotulo_entidade = "Cooperativa" if eh_cooperativa else "Associação"

        aba_ativa = self.request.GET.get("aba", "gestao")
        if aba_ativa not in ("gestao", "membros", "planos"):
            aba_ativa = "gestao"

        # ── Filtro por plano (query string ?plano=ID ou vazio = todos) ────
        todos_os_planos = PlanoDeContribuicao.objects.filter(ativo=True)
        plano_id_param = self.request.GET.get("plano", "")
        plano_selecionado = None
        if plano_id_param.isdigit():
            plano_selecionado = todos_os_planos.filter(pk=int(plano_id_param)).first()

        filtro_plano = Q(plano=plano_selecionado) if plano_selecionado else Q()
        filtro_contrib_plano = Q(contribuicao__plano=plano_selecionado) if plano_selecionado else Q()

        # ── Base de membros ──────────────────────────────────────────────
        total_membros = Associado.objects.count()
        ativos = Associado.objects.filter(ativo=True).count()
        inativos = total_membros - ativos

        # ── Contribuições (filtradas pelo plano quando selecionado) ───────
        em_aberto = Contribuicao.objects.filter(filtro_plano, status=StatusDaContribuicao.EM_ABERTO)
        vencidas = em_aberto.filter(vencimento__lt=hoje)
        valor_em_aberto = em_aberto.aggregate(t=Coalesce(Sum("valor"), ZERO))["t"]
        valor_vencido = vencidas.aggregate(t=Coalesce(Sum("valor"), ZERO))["t"]

        # Contribuições do mês corrente (previsão × realizado)
        contrib_mes = Contribuicao.objects.filter(
            filtro_plano, competencia=competencia_atual
        ).exclude(status=StatusDaContribuicao.CANCELADA)
        receita_prevista = contrib_mes.aggregate(t=Coalesce(Sum("valor"), ZERO))["t"]
        receita_recebida = (
            contrib_mes.filter(status=StatusDaContribuicao.PAGA)
            .aggregate(t=Coalesce(Sum("valor"), ZERO))["t"]
        )

        # Taxa de adimplência do mês
        total_contrib_mes = contrib_mes.count()
        pagas_mes = contrib_mes.filter(status=StatusDaContribuicao.PAGA).count()
        taxa_adimplencia = (
            round((pagas_mes / total_contrib_mes) * 100, 1)
            if total_contrib_mes > 0
            else Decimal("0.0")
        )

        # ── Inadimplência — membros com pelo menos 1 contribuição vencida ─
        inadimplentes_ids = (
            vencidas.values_list("associado_id", flat=True).distinct()
        )
        qtd_inadimplentes = len(set(inadimplentes_ids))
        taxa_inadimplencia = (
            round((qtd_inadimplentes / ativos) * 100, 1) if ativos > 0 else Decimal("0.0")
        )

        # ── Saldo do ledger (livro-razão imutável) ───────────────────────
        saldo = calcular_saldo()

        # ── Receita total acumulada (filtrada pelo plano quando selecionado)
        qs_lancamentos = LancamentoFinanceiro.objects.filter(filtro_contrib_plano)
        receita_total = qs_lancamentos.filter(
            natureza=NaturezaDoLancamento.CREDITO
        ).aggregate(t=Coalesce(Sum("valor"), ZERO))["t"]

        # ── Planos ativos com resumo ─────────────────────────────────────
        planos_ativos = todos_os_planos.annotate(
            membros_vinculados=Count(
                "contribuicoes__associado", distinct=True
            ),
            total_arrecadado=Coalesce(
                Sum(
                    "contribuicoes__valor",
                    filter=Q(contribuicoes__status=StatusDaContribuicao.PAGA),
                ),
                ZERO,
            ),
        )

        # ── Top 10 inadimplentes (vencidas mais antigas primeiro) ────────
        lista_inadimplentes = (
            vencidas
            .values("associado__nome_completo", "associado__documento")
            .annotate(
                qtd_vencidas=Count("id"),
                total_devido=Sum("valor"),
            )
            .order_by("-total_devido")[:10]
        )

        # ── Últimos lançamentos do ledger (filtrados pelo plano) ─────────
        ultimos_lancamentos = (
            qs_lancamentos
            .select_related("associado")
            .order_by("-ocorrido_em", "-id")[:8]
        )

        # ── Lista de membros com pesquisa avançada (aba Associados / Cooperados)
        busca = self.request.GET.get("q", "").strip()
        status_membro = self.request.GET.get("status_membro", "")
        situacao = self.request.GET.get("situacao", "")
        ingresso_de = self.request.GET.get("ingresso_de", "")
        ingresso_ate = self.request.GET.get("ingresso_ate", "")

        qs_membros = Associado.objects.annotate(
            qtd_vencidas=Count(
                "contribuicoes",
                filter=Q(
                    contribuicoes__status=StatusDaContribuicao.EM_ABERTO,
                    contribuicoes__vencimento__lt=hoje,
                ),
            )
        )

        if busca:
            qs_membros = qs_membros.filter(
                Q(nome_completo__icontains=busca)
                | Q(documento__icontains=busca)
                | Q(email__icontains=busca)
                | Q(telefone__icontains=busca)
            )
        if status_membro == "ativos":
            qs_membros = qs_membros.filter(ativo=True)
        elif status_membro == "inativos":
            qs_membros = qs_membros.filter(ativo=False)

        if situacao == "em_dia":
            qs_membros = qs_membros.filter(qtd_vencidas=0)
        elif situacao == "inadimplentes":
            qs_membros = qs_membros.filter(qtd_vencidas__gt=0)

        if ingresso_de:
            qs_membros = qs_membros.filter(data_de_ingresso__gte=ingresso_de)
        if ingresso_ate:
            qs_membros = qs_membros.filter(data_de_ingresso__lte=ingresso_ate)

        lista_membros = qs_membros.order_by("nome_completo")

        # ── Lista de todos os planos (para a aba Planos de Contribuição) ──
        todos_planos_crud = PlanoDeContribuicao.objects.annotate(
            membros_vinculados=Count("contribuicoes__associado", distinct=True),
            total_arrecadado=Coalesce(
                Sum(
                    "contribuicoes__valor",
                    filter=Q(contribuicoes__status=StatusDaContribuicao.PAGA),
                ),
                ZERO,
            ),
        ).order_by("-ativo", "nome")

        # ── Dados para gráficos (últimos 12 meses + distribuição de status)
        meses_labels = []
        serie_esperado = []
        serie_recebido = []
        serie_em_aberto = []
        serie_pendencias = []
        ano_ref, mes_ref = competencia_atual.year, competencia_atual.month
        competencias_12m = []
        for _ in range(12):
            competencias_12m.append(date(ano_ref, mes_ref, 1))
            mes_ref -= 1
            if mes_ref == 0:
                mes_ref = 12
                ano_ref -= 1
        competencias_12m.reverse()

        for comp in competencias_12m:
            qs_comp = Contribuicao.objects.filter(filtro_plano, competencia=comp).exclude(
                status=StatusDaContribuicao.CANCELADA
            )
            esp = qs_comp.aggregate(t=Coalesce(Sum("valor"), ZERO))["t"]
            rec = qs_comp.filter(status=StatusDaContribuicao.PAGA).aggregate(t=Coalesce(Sum("valor"), ZERO))["t"]
            aberto_prazo = qs_comp.filter(
                status=StatusDaContribuicao.EM_ABERTO, vencimento__gte=hoje
            ).aggregate(t=Coalesce(Sum("valor"), ZERO))["t"]
            pend = qs_comp.filter(
                status=StatusDaContribuicao.EM_ABERTO, vencimento__lt=hoje
            ).aggregate(t=Coalesce(Sum("valor"), ZERO))["t"]
            meses_labels.append(comp.strftime("%m/%Y"))
            serie_esperado.append(float(esp))
            serie_recebido.append(float(rec))
            serie_em_aberto.append(float(aberto_prazo))
            serie_pendencias.append(float(pend))

        qtd_pagas_total = Contribuicao.objects.filter(filtro_plano, status=StatusDaContribuicao.PAGA).count()
        qtd_vencidas_total = vencidas.count()
        qtd_a_vencer_total = em_aberto.filter(vencimento__gte=hoje).count()

        def _linha_situacao(nome, pagas, a_vencer, venc):
            tot = pagas + a_vencer + venc
            return {
                "nome": nome,
                "total": tot,
                "pagas_qtd": pagas,
                "pagas_pct": round((pagas / tot) * 100, 1) if tot > 0 else Decimal("0.0"),
                "a_vencer_qtd": a_vencer,
                "a_vencer_pct": round((a_vencer / tot) * 100, 1) if tot > 0 else Decimal("0.0"),
                "vencidas_qtd": venc,
                "vencidas_pct": round((venc / tot) * 100, 1) if tot > 0 else Decimal("0.0"),
            }

        distribuicao_por_plano = {
            "todos": [qtd_pagas_total, qtd_a_vencer_total, qtd_vencidas_total]
        }
        relacao_situacao_planos = []
        for plano in todos_os_planos:
            qs_p = Contribuicao.objects.filter(plano=plano)
            p_pagas = qs_p.filter(status=StatusDaContribuicao.PAGA).count()
            p_aberto = qs_p.filter(status=StatusDaContribuicao.EM_ABERTO)
            p_a_vencer = p_aberto.filter(vencimento__gte=hoje).count()
            p_vencidas = p_aberto.filter(vencimento__lt=hoje).count()
            distribuicao_por_plano[str(plano.pk)] = [p_pagas, p_a_vencer, p_vencidas]
            relacao_situacao_planos.append(_linha_situacao(plano.nome, p_pagas, p_a_vencer, p_vencidas))

        # ── Dados temporais por plano (12 meses) — gráfico de linha no modal ─
        situacao_temporal_por_plano = {}
        for plano in todos_os_planos:
            agg_temporal = (
                Contribuicao.objects.filter(
                    plano=plano, competencia__in=competencias_12m,
                )
                .exclude(status=StatusDaContribuicao.CANCELADA)
                .values("competencia")
                .annotate(
                    pagas=Count("id", filter=Q(status=StatusDaContribuicao.PAGA)),
                    em_aberto=Count(
                        "id",
                        filter=Q(status=StatusDaContribuicao.EM_ABERTO, vencimento__gte=hoje),
                    ),
                    vencidas=Count(
                        "id",
                        filter=Q(status=StatusDaContribuicao.EM_ABERTO, vencimento__lt=hoje),
                    ),
                )
            )
            lookup_comp = {item["competencia"]: item for item in agg_temporal}
            s_pagas, s_aberto, s_vencidas = [], [], []
            for comp in competencias_12m:
                item = lookup_comp.get(comp, {})
                s_pagas.append(item.get("pagas", 0))
                s_aberto.append(item.get("em_aberto", 0))
                s_vencidas.append(item.get("vencidas", 0))
            situacao_temporal_por_plano[str(plano.pk)] = {
                "nome": plano.nome,
                "pagas": s_pagas,
                "em_aberto": s_aberto,
                "vencidas": s_vencidas,
            }

        total_geral_situacao = _linha_situacao(
            "Total geral", qtd_pagas_total, qtd_a_vencer_total, qtd_vencidas_total
        )

        dados_graficos = {
            "meses": meses_labels,
            "esperado": serie_esperado,
            "recebido": serie_recebido,
            "em_aberto": serie_em_aberto,
            "pendencias": serie_pendencias,
            "distribuicao": [qtd_pagas_total, qtd_a_vencer_total, qtd_vencidas_total],
            "distribuicao_por_plano": distribuicao_por_plano,
            "situacao_temporal_por_plano": situacao_temporal_por_plano,
        }

        contexto.update(
            # Abas e rótulos dinâmicos
            aba_ativa=aba_ativa,
            pode_gerenciar=_usuario_pode_gerenciar(self.request.user, organizacao),
            rotulo_membro=rotulo_membro,
            rotulo_membro_singular=rotulo_membro_singular,
            rotulo_entidade=rotulo_entidade,
            # Filtros de pesquisa avançada de membros
            busca=busca,
            status_membro=status_membro,
            situacao=situacao,
            ingresso_de=ingresso_de,
            ingresso_ate=ingresso_ate,
            competencia_atual=competencia_atual,
            eh_cooperativa=eh_cooperativa,
            # Filtro de plano
            todos_os_planos=todos_os_planos,
            plano_selecionado=plano_selecionado,
            # Base de membros
            total_membros=total_membros,
            ativos=ativos,
            inativos=inativos,
            # Financeiro do mês
            receita_prevista=receita_prevista,
            receita_recebida=receita_recebida,
            taxa_adimplencia=taxa_adimplencia,
            # Inadimplência
            contribuicoes_em_aberto=em_aberto.count(),
            valor_em_aberto=valor_em_aberto,
            contribuicoes_vencidas=vencidas.count(),
            valor_vencido=valor_vencido,
            qtd_inadimplentes=qtd_inadimplentes,
            taxa_inadimplencia=taxa_inadimplencia,
            # Ledger
            saldo=saldo,
            receita_total=receita_total,
            # Gráficos
            dados_graficos=dados_graficos,
            relacao_situacao_planos=relacao_situacao_planos,
            total_geral_situacao=total_geral_situacao,
            # Tabelas
            planos_ativos=planos_ativos,
            todos_planos_crud=todos_planos_crud,
            lista_inadimplentes=lista_inadimplentes,
            ultimos_lancamentos=ultimos_lancamentos,
            lista_membros=lista_membros,
        )
        return contexto


class _ExigeGestorOuAdminMixin(UserPassesTestMixin):
    """Restringe criação, edição e exclusão apenas ao gestor da organização ou admin geral."""

    raise_exception = True

    def test_func(self):
        organizacao = getattr(getattr(self, "request", None), "tenant", None)
        return _usuario_pode_gerenciar(self.request.user, organizacao)


class _RotuloMembroMixin(_ExigeGestorOuAdminMixin):
    """Injeta os rótulos dinâmicos (Associado/Cooperado) e salva acesso opcional."""

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        organizacao = getattr(getattr(self, "request", None), "tenant", None)
        eh_cooperativa = organizacao and getattr(organizacao, "tipo", "") == "cooperativa"
        contexto["rotulo_membro"] = "Cooperados" if eh_cooperativa else "Associados"
        contexto["rotulo_membro_singular"] = "Cooperado" if eh_cooperativa else "Associado"
        return contexto

    @transaction.atomic
    def form_valid(self, form):
        self.object = form.save()
        senha = (form.cleaned_data.get("senha") or "").strip()
        if senha and self.object.email:
            Usuario = get_user_model()
            usuario = (
                Usuario.objects.filter(username=self.object.email).first()
                or Usuario.objects.filter(email=self.object.email).first()
            )
            if usuario is None:
                usuario = Usuario.objects.create(
                    username=self.object.email,
                    email=self.object.email,
                    first_name=self.object.nome_completo.split()[0][:150],
                )
            if self.object.usuario_id != usuario.pk:
                self.object.usuario = usuario
                self.object.save(update_fields=["usuario"])
            usuario.set_password(senha)
            usuario.save(update_fields=["password"])

            organizacao = getattr(getattr(self, "request", None), "tenant", None)
            if organizacao:
                VinculoComOrganizacao.objects.get_or_create(
                    usuario=usuario,
                    organizacao=organizacao,
                    defaults={"papel": PapelNaOrganizacao.ASSOCIADO, "ativo": True},
                )
        return redirect(self.get_success_url())


class AssociadoCreateView(LoginRequiredMixin, _RotuloMembroMixin, CreateView):
    """Cadastro de novo associado ou cooperado no painel do tenant."""

    model = Associado
    form_class = FormularioDeAssociado
    template_name = "painel/membro_form.html"

    def get_success_url(self):
        messages.success(self.request, f"{self.object.nome_completo} cadastrado com sucesso.")
        return f"{reverse('painel:inicio')}?aba=membros"


class AssociadoUpdateView(LoginRequiredMixin, _RotuloMembroMixin, UpdateView):
    """Edição de associado ou cooperado no painel do tenant."""

    model = Associado
    form_class = FormularioDeAssociado
    template_name = "painel/membro_form.html"

    def get_success_url(self):
        messages.success(self.request, f"{self.object.nome_completo} atualizado com sucesso.")
        return f"{reverse('painel:inicio')}?aba=membros"


class AssociadoDeleteView(LoginRequiredMixin, _RotuloMembroMixin, DeleteView):
    """Exclusão (ou inativação segura se houver histórico) de associado/cooperado."""

    model = Associado
    template_name = "painel/membro_confirmar_exclusao.html"

    def form_valid(self, form):
        self.object = self.get_object()
        nome = self.object.nome_completo
        try:
            self.object.delete()
            messages.success(self.request, f"{nome} excluído com sucesso.")
        except ProtectedError:
            self.object.ativo = False
            self.object.save(update_fields=["ativo"])
            messages.warning(
                self.request,
                f"{nome} possui contribuições ou lançamentos financeiros vinculados e não pode ser apagado; foi marcado como inativo.",
            )
        return redirect(f"{reverse('painel:inicio')}?aba=membros")


class PlanoCreateView(LoginRequiredMixin, _RotuloMembroMixin, CreateView):
    """Cadastro de novo plano de contribuição da organização."""

    model = PlanoDeContribuicao
    form_class = FormularioDePlanoDeContribuicao
    template_name = "painel/plano_form.html"

    def form_valid(self, form):
        self.object = form.save()
        messages.success(self.request, f"Plano '{self.object.nome}' criado com sucesso.")
        return redirect(f"{reverse('painel:inicio')}?aba=planos")


class PlanoUpdateView(LoginRequiredMixin, _RotuloMembroMixin, UpdateView):
    """Edição de plano de contribuição da organização."""

    model = PlanoDeContribuicao
    form_class = FormularioDePlanoDeContribuicao
    template_name = "painel/plano_form.html"

    def form_valid(self, form):
        self.object = form.save()
        messages.success(self.request, f"Plano '{self.object.nome}' atualizado com sucesso.")
        return redirect(f"{reverse('painel:inicio')}?aba=planos")


class PlanoDeleteView(LoginRequiredMixin, _RotuloMembroMixin, DeleteView):
    """Exclusão (ou inativação segura se houver contribuições) de plano."""

    model = PlanoDeContribuicao
    template_name = "painel/plano_confirmar_exclusao.html"

    def form_valid(self, form):
        self.object = self.get_object()
        nome = self.object.nome
        try:
            self.object.delete()
            messages.success(self.request, f"Plano '{nome}' excluído com sucesso.")
        except ProtectedError:
            self.object.ativo = False
            self.object.save(update_fields=["ativo"])
            messages.warning(
                self.request,
                f"O plano '{nome}' possui contribuições vinculadas e não pode ser apagado; foi marcado como inativo.",
            )
        return redirect(f"{reverse('painel:inicio')}?aba=planos")
