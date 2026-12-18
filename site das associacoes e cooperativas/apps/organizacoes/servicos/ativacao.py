import logging

from django.db import transaction
from django.utils import timezone

from apps.isolamento.contexto import no_schema_publico
from apps.organizacoes.models import FaseDaEtapa, Organizacao
from apps.organizacoes.servicos.etapas_de_provisionamento import ETAPAS_DE_ATIVACAO
from apps.organizacoes.servicos.provisionamento import executar_etapas, garantir_registros_da_ativacao
from apps.organizacoes.servicos.status import alterar_status_da_organizacao
from apps.organizacoes.tipos import StatusDaOrganizacao
from apps.planos_da_plataforma.models import AssinaturaDaOrganizacao, StatusDaAssinatura

logger = logging.getLogger(__name__)


class AtivacaoNaoPermitidaErro(Exception):
    """Pré-condição da ativação não atendida (contrato, assinatura ou status)."""


def iniciar_ativacao(organizacao, responsavel) -> None:
    """
    Demonstração -> ATIVANDO. Exige contrato confirmado e assinatura da plataforma definida.
    Quem confirma o contrato é a equipe interna da KotasPay (nunca a própria organização).
    """
    with no_schema_publico():
        organizacao.refresh_from_db()
        if organizacao.contrato_confirmado_em is None:
            raise AtivacaoNaoPermitidaErro("O contrato ainda não foi confirmado.")
        if not AssinaturaDaOrganizacao.objects.filter(
            organizacao=organizacao,
            status__in=[StatusDaAssinatura.EM_NEGOCIACAO, StatusDaAssinatura.ATIVA],
        ).exists():
            raise AtivacaoNaoPermitidaErro("A organização não possui assinatura de plano da KotasPay.")
    alterar_status_da_organizacao(
        organizacao, StatusDaOrganizacao.ATIVANDO, "Contrato confirmado: iniciando ativação", responsavel
    )
    garantir_registros_da_ativacao(organizacao)


def concluir_ativacao(organizacao_id, responsavel=None) -> bool:
    """Executa (ou retoma) as etapas de ativação e, se tudo der certo, marca a organização como ATIVA."""
    with no_schema_publico():
        organizacao = Organizacao.objects.get(pk=organizacao_id)
    if organizacao.status == StatusDaOrganizacao.FALHA_NO_PROVISIONAMENTO:
        alterar_status_da_organizacao(
            organizacao, StatusDaOrganizacao.ATIVANDO, "Nova tentativa de ativação", responsavel
        )
    if organizacao.status != StatusDaOrganizacao.ATIVANDO:
        raise AtivacaoNaoPermitidaErro(f"A organização está em '{organizacao.status}', não em ativação.")

    if not executar_etapas(organizacao, FaseDaEtapa.ATIVACAO, ETAPAS_DE_ATIVACAO):
        alterar_status_da_organizacao(
            organizacao, StatusDaOrganizacao.FALHA_NO_PROVISIONAMENTO, "Falha em uma etapa da ativação", responsavel
        )
        return False

    with no_schema_publico(), transaction.atomic():
        Organizacao.objects.filter(pk=organizacao.pk).update(
            ambiente_atual_e_de_demonstracao=False, demonstracao_expira_em=None
        )
        AssinaturaDaOrganizacao.objects.filter(
            organizacao=organizacao, status=StatusDaAssinatura.EM_NEGOCIACAO
        ).update(status=StatusDaAssinatura.ATIVA, inicio=timezone.now().date())
    alterar_status_da_organizacao(organizacao, StatusDaOrganizacao.ATIVA, "Ativação concluída", responsavel)
    return True
