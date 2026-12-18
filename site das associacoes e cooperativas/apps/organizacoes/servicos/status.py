from django.db import transaction
from django.utils import timezone

from apps.isolamento.contexto import no_schema_publico
from apps.organizacoes.ciclo_de_vida import validar_transicao
from apps.organizacoes.models import HistoricoDeStatusDaOrganizacao, Organizacao


@transaction.atomic
def alterar_status_da_organizacao(organizacao, novo_status, motivo, responsavel=None):
    """
    ÚNICO caminho para mudar o status de uma organização.

    Valida a transição, grava o histórico (quem, quando, por quê) e atualiza o
    objeto recebido. Roda sempre no schema público (exigência do django-tenants).
    """
    if not (motivo or "").strip():
        raise ValueError("O motivo da mudança de status é obrigatório.")

    with no_schema_publico():
        atual = Organizacao.objects.select_for_update().get(pk=organizacao.pk)
        validar_transicao(atual.status, novo_status)
        status_anterior = atual.status
        agora = timezone.now()
        atual.status = novo_status
        atual.status_atualizado_em = agora
        atual.save(update_fields=["status", "status_atualizado_em"])
        HistoricoDeStatusDaOrganizacao.objects.create(
            organizacao=atual,
            status_anterior=status_anterior,
            status_novo=novo_status,
            motivo=motivo.strip(),
            responsavel=responsavel,
            ocorrido_em=agora,
        )

    organizacao.status = novo_status
    organizacao.status_atualizado_em = agora
    return organizacao
