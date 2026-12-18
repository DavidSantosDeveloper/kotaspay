import logging
from datetime import date

from django.utils import timezone

from apps.consolidacao.models import ColetaDoResumo, ResumoFinanceiroDiario, StatusDaColeta
from apps.isolamento.contexto import no_schema_da_organizacao, no_schema_publico
from apps.organizacoes.models import Organizacao
from apps.organizacoes.tipos import StatusDaOrganizacao

logger = logging.getLogger(__name__)

# Somente organizações ATIVAS entram nos relatórios da plataforma: dados de demonstração são fictícios.
STATUS_CONSOLIDAVEIS = [StatusDaOrganizacao.ATIVA, StatusDaOrganizacao.SUSPENSA]


def coletar_resumo_da_organizacao(organizacao, dia: date) -> None:
    from apps.financeiro.consultas import resumo_do_dia

    inicio = timezone.now()
    try:
        with no_schema_da_organizacao(organizacao):
            resumo = resumo_do_dia(dia)
        with no_schema_publico():
            ResumoFinanceiroDiario.objects.update_or_create(
                organizacao=organizacao, data=dia,
                defaults={
                    "tipo_de_organizacao": organizacao.tipo,
                    "total_recebido": resumo.total_recebido,
                    "total_em_aberto": resumo.total_em_aberto,
                    "quantidade_de_associados_ativos": resumo.quantidade_de_associados_ativos,
                    "quantidade_de_associados_inadimplentes": resumo.quantidade_de_associados_inadimplentes,
                },
            )
            ColetaDoResumo.objects.create(
                organizacao=organizacao, data=dia, status=StatusDaColeta.SUCESSO,
                iniciada_em=inicio, finalizada_em=timezone.now(),
            )
    except Exception as erro:  # noqa: BLE001 - cada tenant é isolado: uma falha não derruba as outras
        logger.exception("Falha ao coletar resumo da organização %s", organizacao.pk)
        with no_schema_publico():
            ColetaDoResumo.objects.create(
                organizacao=organizacao, data=dia, status=StatusDaColeta.FALHA,
                erro=f"{type(erro).__name__}: {erro}"[:2000], iniciada_em=inicio, finalizada_em=timezone.now(),
            )


def coletar_resumos_de_todas_as_organizacoes(dia: date) -> None:
    """Idempotente: rodar de novo para o mesmo dia apenas atualiza os resumos."""
    with no_schema_publico():
        organizacoes = list(Organizacao.objects.filter(status__in=STATUS_CONSOLIDAVEIS))
    for organizacao in organizacoes:
        coletar_resumo_da_organizacao(organizacao, dia)


def divergencias_do_resumo(dia: date) -> list[str]:
    """Compara o total recebido gravado com o recalculado direto do ledger de cada tenant."""
    from apps.financeiro.consultas import total_recebido_no_dia

    divergencias = []
    with no_schema_publico():
        resumos = list(ResumoFinanceiroDiario.objects.filter(data=dia).select_related("organizacao"))
    for resumo in resumos:
        with no_schema_da_organizacao(resumo.organizacao):
            recalculado = total_recebido_no_dia(dia)
        if recalculado != resumo.total_recebido:
            divergencias.append(
                f"organização {resumo.organizacao_id} em {dia}: resumo={resumo.total_recebido} ledger={recalculado}"
            )
    return divergencias
