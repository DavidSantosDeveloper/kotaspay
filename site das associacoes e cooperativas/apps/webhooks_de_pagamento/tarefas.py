import logging

from celery import shared_task
from django.utils import timezone

from apps.isolamento.contexto import no_schema_da_organizacao, no_schema_publico
from apps.isolamento.tarefas import TarefaSempreNoSchemaPublico
from apps.organizacoes.models import Organizacao
from apps.organizacoes.tipos import StatusDaOrganizacao
from apps.pagamentos.referencias import ReferenciaInvalidaErro, extrair_organizacao_id
from apps.webhooks_de_pagamento.gateways import TIPO_PAGAMENTO_CONFIRMADO, obter_gateway
from apps.webhooks_de_pagamento.models import EventoDePagamentoRecebido, StatusDoEventoDePagamento

logger = logging.getLogger(__name__)


def _finalizar(evento, status, detalhe=""):
    with no_schema_publico():
        evento.status = status
        evento.detalhe = detalhe[:2000]
        evento.processado_em = timezone.now()
        evento.save(update_fields=["status", "detalhe", "processado_em"])


@shared_task(base=TarefaSempreNoSchemaPublico, ignore_result=True)
def processar_evento_de_pagamento(evento_id):
    """
    Processa um evento já gravado. A organização é descoberta pela referência da cobrança,
    mas SEMPRE confirmada no banco (existência e status) antes de abrir o schema dela.
    Somente organizações ATIVAS processam pagamentos reais (demonstração é rejeitada).
    """
    from apps.pagamentos.models import Transacao
    from apps.pagamentos.servicos import confirmar_transacao

    with no_schema_publico():
        evento = EventoDePagamentoRecebido.objects.get(pk=evento_id)
    if evento.status != StatusDoEventoDePagamento.RECEBIDO:
        return  # idempotente

    integracao = obter_gateway(evento.gateway)
    if integracao is None:
        return _finalizar(evento, StatusDoEventoDePagamento.REJEITADO, "Gateway não configurado.")
    try:
        interpretado = integracao.interpretador.interpretar(evento.carga)
        organizacao_id = extrair_organizacao_id(interpretado.referencia_da_cobranca)
    except (ReferenciaInvalidaErro, KeyError, ValueError) as erro:
        return _finalizar(evento, StatusDoEventoDePagamento.REJEITADO, f"Evento inválido: {erro}")

    if interpretado.tipo != TIPO_PAGAMENTO_CONFIRMADO:
        return _finalizar(evento, StatusDoEventoDePagamento.PROCESSADO, "Tipo de evento sem ação.")

    with no_schema_publico():
        organizacao = Organizacao.objects.filter(pk=organizacao_id).first()
    if organizacao is None or organizacao.status != StatusDaOrganizacao.ATIVA:
        return _finalizar(evento, StatusDoEventoDePagamento.REJEITADO, "Organização inexistente ou não ativa.")

    try:
        with no_schema_da_organizacao(organizacao):
            transacao = Transacao.objects.get(referencia_da_cobranca=interpretado.referencia_da_cobranca)
            confirmar_transacao(transacao.pk)
    except Exception as erro:  # noqa: BLE001 - registrar a falha no evento
        logger.exception("Falha ao processar o evento %s", evento_id)
        return _finalizar(evento, StatusDoEventoDePagamento.FALHOU, f"{type(erro).__name__}: {erro}")
    _finalizar(evento, StatusDoEventoDePagamento.PROCESSADO)
