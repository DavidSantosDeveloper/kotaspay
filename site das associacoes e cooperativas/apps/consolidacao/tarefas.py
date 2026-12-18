import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.consolidacao.servicos import coletar_resumos_de_todas_as_organizacoes, divergencias_do_resumo
from apps.isolamento.tarefas import TarefaSempreNoSchemaPublico

logger = logging.getLogger("seguranca")


def _ontem():
    return timezone.localdate() - timedelta(days=1)


@shared_task(base=TarefaSempreNoSchemaPublico, ignore_result=True)
def coletar_resumos_do_dia_anterior():
    coletar_resumos_de_todas_as_organizacoes(_ontem())


@shared_task(base=TarefaSempreNoSchemaPublico, ignore_result=True)
def verificar_resumos_consolidados():
    for divergencia in divergencias_do_resumo(_ontem()):
        logger.error("DIVERGÊNCIA DE RESUMO %s", divergencia)
