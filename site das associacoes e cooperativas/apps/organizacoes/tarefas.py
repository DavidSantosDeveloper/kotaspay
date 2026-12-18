import logging

from celery import shared_task
from django.utils import timezone

from apps.isolamento.contexto import no_schema_publico
from apps.isolamento.tarefas import TarefaSempreNoSchemaPublico
from apps.organizacoes.models import Organizacao
from apps.organizacoes.servicos.ativacao import concluir_ativacao
from apps.organizacoes.servicos.provisionamento import ProvisionadorDeOrganizacao
from apps.organizacoes.servicos.status import alterar_status_da_organizacao
from apps.organizacoes.tipos import StatusDaOrganizacao

logger = logging.getLogger(__name__)


@shared_task(base=TarefaSempreNoSchemaPublico, ignore_result=True)
def provisionar_organizacao(organizacao_id):
    ProvisionadorDeOrganizacao().provisionar(organizacao_id)


@shared_task(base=TarefaSempreNoSchemaPublico, ignore_result=True)
def ativar_organizacao(organizacao_id, responsavel_id=None):
    concluir_ativacao(organizacao_id)


@shared_task(base=TarefaSempreNoSchemaPublico, ignore_result=True)
def expirar_demonstracoes_vencidas():
    with no_schema_publico():
        vencidas = list(
            Organizacao.objects.filter(
                status=StatusDaOrganizacao.DEMONSTRACAO, demonstracao_expira_em__lt=timezone.now()
            )
        )
    for organizacao in vencidas:
        alterar_status_da_organizacao(
            organizacao, StatusDaOrganizacao.DEMONSTRACAO_EXPIRADA, "Prazo da demonstração vencido"
        )
        logger.info("Demonstração expirada: organização %s", organizacao.pk)
