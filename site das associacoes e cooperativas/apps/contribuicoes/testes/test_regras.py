from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.contribuicoes.regras.mensalidade_fixa import MensalidadeFixa, vencimento_na_competencia
from apps.contribuicoes.regras.registro import (
    ModuloDeCooperativaDesabilitadoErro,
    RegraDesconhecidaErro,
    obter_regra,
)
from apps.contribuicoes.regras.taxa_extraordinaria import TaxaExtraordinaria


class VencimentoTest(SimpleTestCase):
    def test_dia_31_em_fevereiro_vira_ultimo_dia(self):
        self.assertEqual(vencimento_na_competencia(date(2026, 2, 1), 31), date(2026, 2, 28))

    def test_dia_comum(self):
        self.assertEqual(vencimento_na_competencia(date(2026, 3, 1), 10), date(2026, 3, 10))


class RegrasTest(SimpleTestCase):
    def setUp(self):
        self.plano = SimpleNamespace(valor=Decimal("50.00"), dia_de_vencimento=10, competencia_unica=None)

    def test_mensalidade_fixa_gera_uma_previsao_por_competencia(self):
        previsoes = MensalidadeFixa().gerar_previsoes(self.plano, date(2026, 5, 1))
        self.assertEqual(len(previsoes), 1)
        self.assertEqual(previsoes[0].valor, Decimal("50.00"))
        self.assertEqual(previsoes[0].vencimento, date(2026, 5, 10))

    def test_taxa_extraordinaria_so_na_competencia_definida(self):
        self.plano.competencia_unica = date(2026, 6, 1)
        regra = TaxaExtraordinaria()
        self.assertEqual(regra.gerar_previsoes(self.plano, date(2026, 5, 1)), [])
        self.assertEqual(len(regra.gerar_previsoes(self.plano, date(2026, 6, 1))), 1)


class RegistroDeRegrasTest(SimpleTestCase):
    def test_regra_desconhecida(self):
        with self.assertRaises(RegraDesconhecidaErro):
            obter_regra("inexistente", SimpleNamespace(usa_modulo_de_cooperativa=False))

    def test_modulo_de_cooperativa_desligado_bloqueia(self):
        organizacao = SimpleNamespace(usa_modulo_de_cooperativa=False)
        for tipo in ("cota_parte", "rateio_de_sobras"):
            with self.assertRaises(ModuloDeCooperativaDesabilitadoErro):
                obter_regra(tipo, organizacao)

    def test_modulo_de_cooperativa_ligado_devolve_a_regra_que_ainda_nao_esta_definida(self):
        regra = obter_regra("cota_parte", SimpleNamespace(usa_modulo_de_cooperativa=True))
        with self.assertRaises(NotImplementedError):
            regra.gerar_previsoes(SimpleNamespace(), date(2026, 5, 1))

    def test_regras_do_nucleo_valem_para_qualquer_organizacao(self):
        organizacao = SimpleNamespace(usa_modulo_de_cooperativa=False)
        self.assertIsInstance(obter_regra("mensalidade_fixa", organizacao), MensalidadeFixa)
        self.assertIsInstance(obter_regra("taxa_extraordinaria", organizacao), TaxaExtraordinaria)
