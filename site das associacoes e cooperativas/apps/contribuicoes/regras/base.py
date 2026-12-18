from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class ContribuicaoPrevista:
    """O que uma regra decidiu cobrar de um associado em uma competência."""

    competencia: date
    valor: Decimal
    vencimento: date


class RegraDeContribuicao(ABC):
    """
    Contrato de uma regra de contribuição (mensalidade, taxa, cota-parte, sobras...).

    OCP: regra nova = classe nova decorada com `@registrar_regra(...)`, sem alterar o gerador.
    LSP: qualquer regra pode ser usada no lugar de outra pelo gerador; por isso toda regra
         devolve uma lista (vazia se não houver cobrança na competência) e nunca exige
         parâmetros além destes.
    """

    exige_modulo_de_cooperativa = False

    @abstractmethod
    def gerar_previsoes(self, plano, competencia: date) -> list[ContribuicaoPrevista]:
        ...
