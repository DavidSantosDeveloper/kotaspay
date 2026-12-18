from django.test import TestCase, override_settings

from apps.organizacoes.ciclo_de_vida import TransicaoDeStatusInvalidaErro
from apps.organizacoes.models import (
    EtapaDeProvisionamento,
    ExclusaoDeOrganizacaoProibidaErro,
    FaseDaEtapa,
    HistoricoDeStatusDaOrganizacao,
    Organizacao,
    SchemaImutavelErro,
    StatusDaEtapa,
)
from apps.organizacoes.servicos.etapas_de_provisionamento import (
    DescarteNaoPermitidoErro,
    EtapaDoProvisionamento,
    descartar_schema_de_demonstracao,
)
from apps.organizacoes.servicos.provisionamento import executar_etapas
from apps.organizacoes.servicos.status import alterar_status_da_organizacao
from apps.organizacoes.tipos import StatusDaOrganizacao, TipoDeOrganizacao


class BaseDeOrganizacaoNoSchemaPublico(TestCase):
    def setUp(self):
        self.organizacao = Organizacao.objects.create(
            schema_name="org_teste_a1b2c3", nome="Teste", subdominio="teste", tipo=TipoDeOrganizacao.ASSOCIACAO,
        )


class AlteracaoDeStatusTest(BaseDeOrganizacaoNoSchemaPublico):
    def test_transicao_valida_grava_historico(self):
        alterar_status_da_organizacao(self.organizacao, StatusDaOrganizacao.DEMONSTRACAO, "Provisionado")
        self.organizacao.refresh_from_db()
        self.assertEqual(self.organizacao.status, StatusDaOrganizacao.DEMONSTRACAO)
        registro = HistoricoDeStatusDaOrganizacao.objects.get()
        self.assertEqual((registro.status_anterior, registro.status_novo), ("provisionando", "demonstracao"))
        self.assertEqual(registro.motivo, "Provisionado")

    def test_transicao_invalida_nao_altera_nem_grava_historico(self):
        with self.assertRaises(TransicaoDeStatusInvalidaErro):
            alterar_status_da_organizacao(self.organizacao, StatusDaOrganizacao.ATIVA, "Pulando etapas")
        self.organizacao.refresh_from_db()
        self.assertEqual(self.organizacao.status, StatusDaOrganizacao.PROVISIONANDO)
        self.assertFalse(HistoricoDeStatusDaOrganizacao.objects.exists())

    def test_motivo_e_obrigatorio(self):
        for motivo in ["", "   ", None]:
            with self.assertRaises(ValueError):
                alterar_status_da_organizacao(self.organizacao, StatusDaOrganizacao.DEMONSTRACAO, motivo)


class ProtecoesDaOrganizacaoTest(BaseDeOrganizacaoNoSchemaPublico):
    def test_schema_e_imutavel(self):
        self.organizacao.schema_name = "org_outro_ffffff"
        with self.assertRaises(SchemaImutavelErro):
            self.organizacao.save()

    @override_settings(PERMITIR_EXCLUSAO_DE_ORGANIZACAO=False)
    def test_organizacao_nao_pode_ser_apagada(self):
        with self.assertRaises(ExclusaoDeOrganizacaoProibidaErro):
            self.organizacao.delete()


class EtapaFalsa(EtapaDoProvisionamento):
    def __init__(self, codigo, falhar=False):
        self.codigo = codigo
        self.falhar = falhar
        self.execucoes = 0

    def executar(self, organizacao, registro_da_etapa):
        self.execucoes += 1
        if self.falhar:
            raise RuntimeError("falha simulada")


class ExecucaoDeEtapasTest(BaseDeOrganizacaoNoSchemaPublico):
    def test_todas_as_etapas_concluidas(self):
        etapas = [EtapaFalsa("a"), EtapaFalsa("b")]
        self.assertTrue(executar_etapas(self.organizacao, FaseDaEtapa.PROVISIONAMENTO, etapas))
        status = set(EtapaDeProvisionamento.objects.values_list("status", flat=True))
        self.assertEqual(status, {StatusDaEtapa.CONCLUIDA})

    def test_falha_e_registrada_e_interrompe(self):
        primeira, segunda, terceira = EtapaFalsa("a"), EtapaFalsa("b", falhar=True), EtapaFalsa("c")
        self.assertFalse(executar_etapas(self.organizacao, FaseDaEtapa.PROVISIONAMENTO, [primeira, segunda, terceira]))
        registro = EtapaDeProvisionamento.objects.get(codigo="b")
        self.assertEqual(registro.status, StatusDaEtapa.FALHOU)
        self.assertIn("falha simulada", registro.erro)
        self.assertEqual(terceira.execucoes, 0)
        self.assertEqual(EtapaDeProvisionamento.objects.get(codigo="c").status, StatusDaEtapa.PENDENTE)

    def test_retomada_nao_repete_etapas_concluidas(self):
        primeira, segunda = EtapaFalsa("a"), EtapaFalsa("b", falhar=True)
        executar_etapas(self.organizacao, FaseDaEtapa.PROVISIONAMENTO, [primeira, segunda])
        segunda.falhar = False
        self.assertTrue(executar_etapas(self.organizacao, FaseDaEtapa.PROVISIONAMENTO, [primeira, segunda]))
        self.assertEqual(primeira.execucoes, 1)  # não repetiu
        self.assertEqual(segunda.execucoes, 2)
        self.assertEqual(EtapaDeProvisionamento.objects.get(codigo="b").tentativas, 2)


class DescarteDoSchemaDeDemonstracaoTest(BaseDeOrganizacaoNoSchemaPublico):
    def test_proibido_fora_da_ativacao(self):
        for status in [StatusDaOrganizacao.DEMONSTRACAO, StatusDaOrganizacao.ATIVA, StatusDaOrganizacao.PROVISIONANDO]:
            Organizacao.objects.filter(pk=self.organizacao.pk).update(status=status)
            with self.assertRaises(DescarteNaoPermitidoErro):
                descartar_schema_de_demonstracao(self.organizacao)

    def test_proibido_quando_o_ambiente_nao_e_de_demonstracao(self):
        Organizacao.objects.filter(pk=self.organizacao.pk).update(
            status=StatusDaOrganizacao.ATIVANDO, ambiente_atual_e_de_demonstracao=False
        )
        with self.assertRaises(DescarteNaoPermitidoErro):
            descartar_schema_de_demonstracao(self.organizacao)
