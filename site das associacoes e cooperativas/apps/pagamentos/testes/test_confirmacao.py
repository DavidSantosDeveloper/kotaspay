from datetime import date
from decimal import Decimal

from django_tenants.test.cases import TenantTestCase

from apps.associados.models import Associado
from apps.contribuicoes.models import Contribuicao, PlanoDeContribuicao, StatusDaContribuicao, TipoDeRegra
from apps.contribuicoes.servicos import gerar_contribuicoes_da_competencia
from apps.financeiro.models import LancamentoFinanceiro
from apps.financeiro.servicos import calcular_saldo
from apps.organizacoes.tipos import StatusDaOrganizacao, TipoDeOrganizacao
from apps.pagamentos.models import MeioDePagamento, StatusDaTransacao
from apps.pagamentos.servicos import confirmar_transacao, criar_transacao_para_contribuicao


class ConfirmacaoDePagamentoTest(TenantTestCase):
    @classmethod
    def setup_tenant(cls, tenant):
        tenant.nome = "Org de pagamentos"
        tenant.tipo = TipoDeOrganizacao.ASSOCIACAO
        tenant.status = StatusDaOrganizacao.ATIVA
        tenant.auto_create_schema = True

    def setUp(self):
        self.associado = Associado.objects.create(nome_completo="Fulana", documento="22222222222")
        self.plano = PlanoDeContribuicao.objects.create(
            nome="Mensalidade", tipo_de_regra=TipoDeRegra.MENSALIDADE_FIXA, valor=Decimal("40.00"), dia_de_vencimento=5
        )
        gerar_contribuicoes_da_competencia(self.tenant, date(2026, 5, 1))
        self.contribuicao = Contribuicao.objects.get()

    def test_geracao_de_contribuicoes_e_idempotente(self):
        self.assertEqual(gerar_contribuicoes_da_competencia(self.tenant, date(2026, 5, 1)), 0)
        self.assertEqual(Contribuicao.objects.count(), 1)

    def test_confirmacao_paga_a_contribuicao_e_lanca_no_ledger(self):
        transacao = criar_transacao_para_contribuicao(self.tenant, self.contribuicao, MeioDePagamento.PIX)
        confirmar_transacao(transacao.pk)
        transacao.refresh_from_db()
        self.contribuicao.refresh_from_db()
        self.assertEqual(transacao.status, StatusDaTransacao.CONFIRMADA)
        self.assertEqual(self.contribuicao.status, StatusDaContribuicao.PAGA)
        self.assertEqual(calcular_saldo(), Decimal("40.00"))

    def test_confirmacao_repetida_nao_duplica_lancamento(self):
        transacao = criar_transacao_para_contribuicao(self.tenant, self.contribuicao, MeioDePagamento.PIX)
        confirmar_transacao(transacao.pk)
        confirmar_transacao(transacao.pk)  # webhook reenviado
        self.assertEqual(LancamentoFinanceiro.objects.count(), 1)
        self.assertEqual(calcular_saldo(), Decimal("40.00"))
