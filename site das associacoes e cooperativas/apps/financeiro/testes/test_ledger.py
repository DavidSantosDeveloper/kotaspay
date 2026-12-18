from decimal import Decimal

from django.db import DatabaseError, connection, transaction
from django_tenants.test.cases import TenantTestCase

from apps.financeiro.excecoes import EstornoNaoPermitidoErro, LancamentoImutavelErro
from apps.financeiro.models import LancamentoFinanceiro, NaturezaDoLancamento, OrigemDoLancamento
from apps.financeiro.servicos import calcular_saldo, estornar_lancamento
from apps.organizacoes.tipos import StatusDaOrganizacao, TipoDeOrganizacao


class LedgerImutavelTest(TenantTestCase):
    """Camadas de proteção do ledger: modelo, queryset e (principalmente) o banco."""

    @classmethod
    def setup_tenant(cls, tenant):
        tenant.nome = "Org do ledger"
        tenant.tipo = TipoDeOrganizacao.ASSOCIACAO
        tenant.status = StatusDaOrganizacao.ATIVA
        tenant.auto_create_schema = True

    def _lancamento(self, valor="10.00", natureza=NaturezaDoLancamento.CREDITO, **extra):
        return LancamentoFinanceiro.objects.create(
            natureza=natureza, origem=OrigemDoLancamento.LANCAMENTO_MANUAL, valor=Decimal(valor), **extra
        )

    # --- camada do modelo ---
    def test_modelo_nao_permite_alterar(self):
        lancamento = self._lancamento()
        lancamento.valor = Decimal("99.00")
        with self.assertRaises(LancamentoImutavelErro):
            lancamento.save()

    def test_modelo_nao_permite_apagar(self):
        with self.assertRaises(LancamentoImutavelErro):
            self._lancamento().delete()

    def test_queryset_bloqueia_escrita_em_massa(self):
        self._lancamento()
        with self.assertRaises(LancamentoImutavelErro):
            LancamentoFinanceiro.objects.update(valor=Decimal("1.00"))
        with self.assertRaises(LancamentoImutavelErro):
            LancamentoFinanceiro.objects.all().delete()

    # --- camada do banco: SQL cru ignora o ORM, mas não os triggers ---
    def _executar_sql(self, comando, parametros=None):
        with self.assertRaises(DatabaseError), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(comando, parametros)

    def test_banco_bloqueia_update_por_sql_cru(self):
        lancamento = self._lancamento()
        self._executar_sql("UPDATE financeiro_lancamentofinanceiro SET valor = 1 WHERE id = %s", [lancamento.pk])

    def test_banco_bloqueia_delete_por_sql_cru(self):
        lancamento = self._lancamento()
        self._executar_sql("DELETE FROM financeiro_lancamentofinanceiro WHERE id = %s", [lancamento.pk])

    def test_banco_bloqueia_truncate(self):
        self._lancamento()
        self._executar_sql("TRUNCATE TABLE financeiro_lancamentofinanceiro")

    def test_valor_deve_ser_positivo(self):
        with self.assertRaises(DatabaseError), transaction.atomic():
            self._lancamento(valor="0.00")

    # --- regras de negócio ---
    def test_estorno_cria_lancamento_contrario_e_so_uma_vez(self):
        original = self._lancamento("30.00")
        estorno = estornar_lancamento(original, "Pagamento em duplicidade")
        self.assertEqual(estorno.natureza, NaturezaDoLancamento.DEBITO)
        self.assertEqual(estorno.lancamento_estornado_id, original.pk)
        self.assertEqual(calcular_saldo(), Decimal("0.00"))
        with self.assertRaises(EstornoNaoPermitidoErro):
            estornar_lancamento(original, "Tentativa repetida")
        with self.assertRaises(EstornoNaoPermitidoErro):
            estornar_lancamento(estorno, "Estornar estorno")

    def test_estorno_exige_motivo(self):
        with self.assertRaises(EstornoNaoPermitidoErro):
            estornar_lancamento(self._lancamento(), "  ")

    def test_saldo_e_calculado_a_partir_dos_lancamentos(self):
        self.assertEqual(calcular_saldo(), Decimal("0.00"))
        self._lancamento("100.00")
        self._lancamento("30.00", natureza=NaturezaDoLancamento.DEBITO)
        self.assertEqual(calcular_saldo(), Decimal("70.00"))

    def test_referencia_externa_garante_idempotencia(self):
        self._lancamento(referencia_externa="ref-1")
        with self.assertRaises(DatabaseError), transaction.atomic():
            self._lancamento(referencia_externa="ref-1")
