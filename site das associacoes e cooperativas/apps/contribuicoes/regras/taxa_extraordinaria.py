from datetime import date

from apps.contribuicoes.models import TipoDeRegra
from apps.contribuicoes.regras.base import ContribuicaoPrevista, RegraDeContribuicao
from apps.contribuicoes.regras.mensalidade_fixa import vencimento_na_competencia
from apps.contribuicoes.regras.registro import registrar_regra


@registrar_regra(TipoDeRegra.TAXA_EXTRAORDINARIA)
class TaxaExtraordinaria(RegraDeContribuicao):
    """Cobrança única: só gera previsão na competência definida no plano."""

    def gerar_previsoes(self, plano, competencia: date) -> list[ContribuicaoPrevista]:
        if plano.competencia_unica != competencia:
            return []
        return [
            ContribuicaoPrevista(
                competencia=competencia,
                valor=plano.valor,
                vencimento=vencimento_na_competencia(competencia, plano.dia_de_vencimento),
            )
        ]
