from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Case, DecimalField, F, Sum, When
from django.db.models.functions import Coalesce

from apps.financeiro.excecoes import EstornoNaoPermitidoErro
from apps.financeiro.models import LancamentoFinanceiro, NaturezaDoLancamento, OrigemDoLancamento


def registrar_pagamento_confirmado(transacao) -> LancamentoFinanceiro:
    """Crédito de um pagamento confirmado. Idempotente pela referência da cobrança."""
    contribuicao = transacao.contribuicao
    try:
        with transaction.atomic():
            return LancamentoFinanceiro.objects.create(
                natureza=NaturezaDoLancamento.CREDITO,
                origem=OrigemDoLancamento.PAGAMENTO_CONFIRMADO,
                valor=transacao.valor,
                competencia=contribuicao.competencia,
                descricao=f"Pagamento de contribuição #{contribuicao.pk}",
                associado=contribuicao.associado,
                contribuicao=contribuicao,
                transacao=transacao,
                referencia_externa=transacao.referencia_da_cobranca,
            )
    except IntegrityError:
        # Lançamento já existente para esta referência (webhook repetido): devolve o existente.
        return LancamentoFinanceiro.objects.get(
            origem=OrigemDoLancamento.PAGAMENTO_CONFIRMADO,
            referencia_externa=transacao.referencia_da_cobranca,
        )


@transaction.atomic
def estornar_lancamento(lancamento: LancamentoFinanceiro, motivo: str, responsavel=None) -> LancamentoFinanceiro:
    """Correção por ESTORNO: novo lançamento de sinal contrário. Só uma vez por lançamento."""
    if not (motivo or "").strip():
        raise EstornoNaoPermitidoErro("O motivo do estorno é obrigatório.")
    if lancamento.origem == OrigemDoLancamento.ESTORNO:
        raise EstornoNaoPermitidoErro("Não é possível estornar um estorno.")
    if LancamentoFinanceiro.objects.filter(lancamento_estornado=lancamento).exists():
        raise EstornoNaoPermitidoErro("Este lançamento já foi estornado.")

    natureza_contraria = (
        NaturezaDoLancamento.DEBITO
        if lancamento.natureza == NaturezaDoLancamento.CREDITO
        else NaturezaDoLancamento.CREDITO
    )
    return LancamentoFinanceiro.objects.create(
        natureza=natureza_contraria,
        origem=OrigemDoLancamento.ESTORNO,
        valor=lancamento.valor,
        competencia=lancamento.competencia,
        descricao=f"Estorno do lançamento #{lancamento.pk}: {motivo.strip()}"[:255],
        associado=lancamento.associado,
        contribuicao=lancamento.contribuicao,
        transacao=lancamento.transacao,
        lancamento_estornado=lancamento,
        registrado_por=responsavel,
    )


def calcular_saldo() -> Decimal:
    """Saldo = créditos − débitos, sempre derivado dos lançamentos (nunca armazenado)."""
    saldo = LancamentoFinanceiro.objects.aggregate(
        saldo=Coalesce(
            Sum(
                Case(
                    When(natureza=NaturezaDoLancamento.CREDITO, then=F("valor")),
                    default=-F("valor"),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                )
            ),
            Decimal("0.00"),
            output_field=DecimalField(max_digits=14, decimal_places=2),
        )
    )["saldo"]
    return saldo
