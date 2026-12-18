from datetime import date

from django.db import transaction

from apps.associados.models import Associado
from apps.contribuicoes.models import Contribuicao, PlanoDeContribuicao
from apps.contribuicoes.regras.registro import obter_regra


@transaction.atomic
def gerar_contribuicoes_da_competencia(organizacao, competencia: date) -> int:
    """
    Gera as contribuições de uma competência para todos os associados ativos, conforme
    a regra de cada plano ativo. Idempotente (constraint única por associado/plano/competência).
    Deve ser chamado já dentro do schema da organização.
    """
    criadas = 0
    for plano in PlanoDeContribuicao.objects.filter(ativo=True):
        regra = obter_regra(plano.tipo_de_regra, organizacao)
        previsoes = regra.gerar_previsoes(plano, competencia)
        if not previsoes:
            continue
        for associado in Associado.objects.filter(ativo=True):
            for previsao in previsoes:
                _, criada = Contribuicao.objects.get_or_create(
                    associado=associado, plano=plano, competencia=previsao.competencia,
                    defaults={"valor": previsao.valor, "vencimento": previsao.vencimento},
                )
                criadas += int(criada)
    return criadas
