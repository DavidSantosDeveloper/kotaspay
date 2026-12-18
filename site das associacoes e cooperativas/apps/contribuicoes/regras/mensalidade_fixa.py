from calendar import monthrange
from datetime import date

from apps.contribuicoes.models import TipoDeRegra
from apps.contribuicoes.regras.base import ContribuicaoPrevista, RegraDeContribuicao
from apps.contribuicoes.regras.registro import registrar_regra


def vencimento_na_competencia(competencia: date, dia_de_vencimento: int) -> date:
    """Dia de vencimento limitado ao último dia do mês (ex.: dia 31 em fevereiro)."""
    ultimo_dia = monthrange(competencia.year, competencia.month)[1]
    return competencia.replace(day=min(dia_de_vencimento, ultimo_dia))


@registrar_regra(TipoDeRegra.MENSALIDADE_FIXA)
class MensalidadeFixa(RegraDeContribuicao):
    def gerar_previsoes(self, plano, competencia: date) -> list[ContribuicaoPrevista]:
        return [
            ContribuicaoPrevista(
                competencia=competencia,
                valor=plano.valor,
                vencimento=vencimento_na_competencia(competencia, plano.dia_de_vencimento),
            )
        ]
