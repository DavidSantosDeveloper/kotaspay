"""
Provisionamento e ativação de ponta a ponta, com schema REAL (cria schema, aplica migrações,
carrega demonstração, descarta e recria). Mais lentos que os demais: criam schemas de verdade.
"""

from decimal import Decimal

from django.conf import settings
from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from django_tenants.utils import schema_context, schema_exists

from apps.acessos.models import PapelNaOrganizacao, VinculoComOrganizacao
from apps.associados.models import Associado
from apps.contribuicoes.models import PlanoDeContribuicao
from apps.financeiro.models import LancamentoFinanceiro
from apps.isolamento.estrutura import triggers_do_ledger_ausentes
from apps.organizacoes.models import Dominio, EtapaDeProvisionamento, FaseDaEtapa, Organizacao, StatusDaEtapa
from apps.organizacoes.servicos.ativacao import AtivacaoNaoPermitidaErro, concluir_ativacao, iniciar_ativacao
from apps.organizacoes.servicos.cadastro import cadastrar_organizacao
from apps.organizacoes.servicos.provisionamento import ProvisionadorDeOrganizacao
from apps.organizacoes.tipos import StatusDaOrganizacao, TipoDeOrganizacao
from apps.planos_da_plataforma.models import AssinaturaDaOrganizacao, PlanoDaKotasPay, StatusDaAssinatura
from apps.usuarios.models import Usuario


def _tabelas_do_schema(nome_do_schema):
    with connection.cursor() as cursor:
        cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = %s", [nome_do_schema])
        return {linha[0] for linha in cursor.fetchall()}


class BaseComOrganizacaoProvisionada(TestCase):
    def setUp(self):
        # O cadastro agenda o provisionamento em on_commit, que nunca roda dentro de TestCase:
        # por isso o provisionamento é chamado explicitamente.
        self.organizacao = cadastrar_organizacao(
            nome="Associação Laços Solidários", tipo=TipoDeOrganizacao.ASSOCIACAO,
            nome_do_gestor="Gestora Teste", email_do_gestor="Gestora@Exemplo.com",
        )


class ProvisionamentoRealTest(BaseComOrganizacaoProvisionada):
    def test_provisionamento_completo(self):
        self.assertTrue(ProvisionadorDeOrganizacao().provisionar(self.organizacao.pk))

        self.organizacao.refresh_from_db()
        self.assertEqual(self.organizacao.status, StatusDaOrganizacao.DEMONSTRACAO)
        self.assertIsNotNone(self.organizacao.demonstracao_expira_em)
        self.assertTrue(self.organizacao.ambiente_atual_e_de_demonstracao)

        # Etapas
        status_das_etapas = set(
            EtapaDeProvisionamento.objects.filter(organizacao=self.organizacao).values_list("status", flat=True)
        )
        self.assertEqual(status_das_etapas, {StatusDaEtapa.CONCLUIDA})

        # Schema, tabelas do tenant e proteções do ledger
        self.assertTrue(schema_exists(self.organizacao.schema_name))
        tabelas = _tabelas_do_schema(self.organizacao.schema_name)
        self.assertIn("financeiro_lancamentofinanceiro", tabelas)
        self.assertNotIn("organizacoes_organizacao", tabelas)  # tabelas compartilhadas ficam só no public
        self.assertEqual(triggers_do_ledger_ausentes(self.organizacao.schema_name), set())

        # Domínio e gestor
        dominio = Dominio.objects.get(tenant=self.organizacao)
        self.assertEqual(dominio.domain, f"{self.organizacao.subdominio}.{settings.DOMINIO_BASE_DA_PLATAFORMA}")
        usuario = Usuario.objects.get(username="gestora@exemplo.com")
        self.assertFalse(usuario.has_usable_password())
        vinculo = VinculoComOrganizacao.objects.get(usuario=usuario, organizacao=self.organizacao)
        self.assertEqual(vinculo.papel, PapelNaOrganizacao.GESTOR)

        # Dados de demonstração (fictícios, sem e-mail) e ledger com movimento
        with schema_context(self.organizacao.schema_name):
            self.assertEqual(Associado.objects.count(), 10)
            self.assertFalse(Associado.objects.exclude(email="").exists())
            self.assertGreater(LancamentoFinanceiro.objects.count(), 0)

    def test_provisionar_de_novo_e_idempotente(self):
        provisionador = ProvisionadorDeOrganizacao()
        provisionador.provisionar(self.organizacao.pk)
        with self.assertRaises(ValueError):  # já está em demonstração
            provisionador.provisionar(self.organizacao.pk)
        with schema_context(self.organizacao.schema_name):
            self.assertEqual(Associado.objects.count(), 10)


class AtivacaoRealTest(TransactionTestCase):
    def _limpar_schemas_de_tenants(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name LIKE 'org_%'")
            for (schema,) in cursor.fetchall():
                cursor.execute(f"DROP SCHEMA IF EXISTS {connection.ops.quote_name(schema)} CASCADE")

    def setUp(self):
        self._limpar_schemas_de_tenants()
        self.organizacao = cadastrar_organizacao(
            nome="Associação Laços Solidários", tipo=TipoDeOrganizacao.ASSOCIACAO,
            nome_do_gestor="Gestora Teste", email_do_gestor="Gestora@Exemplo.com",
        )
        self.organizacao.refresh_from_db()
        if self.organizacao.status == StatusDaOrganizacao.PROVISIONANDO:
            ProvisionadorDeOrganizacao().provisionar(self.organizacao.pk)
        self.equipe = Usuario.objects.create_user("equipe_kotaspay", "equipe@kotaspay.com", "x")

    def tearDown(self):
        self._limpar_schemas_de_tenants()

    def _preparar_contrato(self):
        plano = PlanoDaKotasPay.objects.create(nome="Básico", valor_mensal=Decimal("100.00"))
        AssinaturaDaOrganizacao.objects.create(organizacao=self.organizacao, plano=plano)
        Organizacao.objects.filter(pk=self.organizacao.pk).update(contrato_confirmado_em=timezone.now())

    def test_ativacao_exige_contrato_e_assinatura(self):
        with self.assertRaises(AtivacaoNaoPermitidaErro):
            iniciar_ativacao(self.organizacao, self.equipe)  # sem contrato
        Organizacao.objects.filter(pk=self.organizacao.pk).update(contrato_confirmado_em=timezone.now())
        with self.assertRaises(AtivacaoNaoPermitidaErro):
            iniciar_ativacao(self.organizacao, self.equipe)  # com contrato, mas sem assinatura
        self.organizacao.refresh_from_db()
        self.assertEqual(self.organizacao.status, StatusDaOrganizacao.DEMONSTRACAO)

    def test_ativacao_recria_o_schema_limpo_e_preserva_a_configuracao(self):
        self._preparar_contrato()
        iniciar_ativacao(self.organizacao, self.equipe)
        self.organizacao.refresh_from_db()
        self.assertEqual(self.organizacao.status, StatusDaOrganizacao.ATIVANDO)

        self.assertTrue(concluir_ativacao(self.organizacao.pk))

        self.organizacao.refresh_from_db()
        self.assertEqual(self.organizacao.status, StatusDaOrganizacao.ATIVA)
        self.assertFalse(self.organizacao.ambiente_atual_e_de_demonstracao)
        self.assertIsNone(self.organizacao.demonstracao_expira_em)
        self.assertEqual(
            AssinaturaDaOrganizacao.objects.get(organizacao=self.organizacao).status, StatusDaAssinatura.ATIVA
        )

        with schema_context(self.organizacao.schema_name):
            # Dados de demonstração NÃO entram no ledger real
            self.assertEqual(LancamentoFinanceiro.objects.count(), 0)
            self.assertEqual(Associado.objects.count(), 0)
            # A configuração foi preservada
            self.assertEqual(PlanoDeContribuicao.objects.filter(nome__startswith="Mensalidade").count(), 1)
        self.assertEqual(triggers_do_ledger_ausentes(self.organizacao.schema_name), set())

        etapas = EtapaDeProvisionamento.objects.filter(organizacao=self.organizacao, fase=FaseDaEtapa.ATIVACAO)
        self.assertEqual({e.status for e in etapas}, {StatusDaEtapa.CONCLUIDA})

    def test_organizacao_ativa_nao_pode_ter_o_schema_descartado_de_novo(self):
        from apps.organizacoes.servicos.etapas_de_provisionamento import (
            DescarteNaoPermitidoErro,
            descartar_schema_de_demonstracao,
        )

        self._preparar_contrato()
        iniciar_ativacao(self.organizacao, self.equipe)
        concluir_ativacao(self.organizacao.pk)
        with self.assertRaises(DescarteNaoPermitidoErro):
            descartar_schema_de_demonstracao(self.organizacao)
        self.assertTrue(schema_exists(self.organizacao.schema_name))
