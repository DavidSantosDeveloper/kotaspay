from django.db import transaction
from django.utils import timezone

from apps.contribuicoes.models import Contribuicao, StatusDaContribuicao
from apps.financeiro.servicos import registrar_pagamento_confirmado
from apps.pagamentos.models import StatusDaTransacao, Transacao
from apps.pagamentos.referencias import gerar_referencia_da_cobranca


class TransacaoNaoConfirmavelErro(Exception):
    pass


def criar_transacao_para_contribuicao(organizacao, contribuicao: Contribuicao, meio: str) -> Transacao:
    return Transacao.objects.create(
        contribuicao=contribuicao,
        valor=contribuicao.valor,
        meio=meio,
        referencia_da_cobranca=gerar_referencia_da_cobranca(organizacao.pk),
    )


@transaction.atomic
def confirmar_transacao(transacao_id: int) -> Transacao:
    """
    Confirma o pagamento: marca a transação e a contribuição como pagas e lança o
    crédito no ledger. IDEMPOTENTE (webhooks repetidos não duplicam lançamento) e
    atômico (tudo ou nada). Deve ser chamado dentro do schema da organização.
    """
    transacao = Transacao.objects.select_for_update().select_related("contribuicao").get(pk=transacao_id)
    if transacao.status == StatusDaTransacao.CONFIRMADA:
        return transacao
    if transacao.status != StatusDaTransacao.PENDENTE:
        raise TransacaoNaoConfirmavelErro(f"Transação em '{transacao.status}' não pode ser confirmada.")

    transacao.status = StatusDaTransacao.CONFIRMADA
    transacao.confirmada_em = timezone.now()
    transacao.save(update_fields=["status", "confirmada_em"])

    contribuicao = transacao.contribuicao
    contribuicao.status = StatusDaContribuicao.PAGA
    contribuicao.save(update_fields=["status"])

    registrar_pagamento_confirmado(transacao)
    return transacao
