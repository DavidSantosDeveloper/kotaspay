from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.db.models import Case, DecimalField, F, Sum, When
from django.db.models.functions import Coalesce

from apps.associados.models import Associado
from apps.contribuicoes.models import Contribuicao, StatusDaContribuicao
from apps.financeiro.models import LancamentoFinanceiro, NaturezaDoLancamento


@dataclass(frozen=True)
class ResumoDoDia:
    total_recebido: Decimal
    total_em_aberto: Decimal
    quantidade_de_associados_ativos: int
    quantidade_de_associados_inadimplentes: int


def total_recebido_no_dia(dia: date) -> Decimal:
    """Créditos − débitos (estornos) ocorridos no dia, direto do ledger."""
    saida = DecimalField(max_digits=14, decimal_places=2)
    return LancamentoFinanceiro.objects.filter(ocorrido_em__date=dia).aggregate(
        total=Coalesce(
            Sum(
                Case(
                    When(natureza=NaturezaDoLancamento.CREDITO, then=F("valor")),
                    default=-F("valor"),
                    output_field=saida,
                )
            ),
            Decimal("0.00"),
            output_field=saida,
        )
    )["total"]


def resumo_do_dia(dia: date) -> ResumoDoDia:
    """Agregados do dia (sem dados pessoais) — usados pela consolidação da plataforma."""
    saida = DecimalField(max_digits=14, decimal_places=2)
    em_aberto = Contribuicao.objects.filter(status=StatusDaContribuicao.EM_ABERTO)
    return ResumoDoDia(
        total_recebido=total_recebido_no_dia(dia),
        total_em_aberto=em_aberto.aggregate(total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=saida))["total"],
        quantidade_de_associados_ativos=Associado.objects.filter(ativo=True).count(),
        quantidade_de_associados_inadimplentes=em_aberto.filter(vencimento__lt=dia)
        .values("associado_id").distinct().count(),
    )
