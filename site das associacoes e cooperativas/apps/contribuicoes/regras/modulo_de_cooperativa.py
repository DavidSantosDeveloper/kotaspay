"""
Regras do MÓDULO DE COOPERATIVA — reservadas, NÃO implementadas.

Pendente de validação com a gestão e um contador do setor (decisão 12 em
docs/DECISOES_MULTITENANT.md). Ficam registradas, mas só são aceitas para
organizações com `usa_modulo_de_cooperativa=True`.
"""

from datetime import date

from apps.contribuicoes.models import TipoDeRegra
from apps.contribuicoes.regras.base import ContribuicaoPrevista, RegraDeContribuicao
from apps.contribuicoes.regras.registro import registrar_regra

MENSAGEM = "Regra do módulo de cooperativa ainda não definida (aguardando validação da gestão)."


@registrar_regra(TipoDeRegra.COTA_PARTE)
class IntegralizacaoDeCotaParte(RegraDeContribuicao):
    exige_modulo_de_cooperativa = True

    def gerar_previsoes(self, plano, competencia: date) -> list[ContribuicaoPrevista]:
        raise NotImplementedError(MENSAGEM)


@registrar_regra(TipoDeRegra.RATEIO_DE_SOBRAS)
class RateioDeSobras(RegraDeContribuicao):
    exige_modulo_de_cooperativa = True

    def gerar_previsoes(self, plano, competencia: date) -> list[ContribuicaoPrevista]:
        raise NotImplementedError(MENSAGEM)
