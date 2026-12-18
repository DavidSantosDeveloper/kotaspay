import logging
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.isolamento.contexto import no_schema_publico
from apps.organizacoes.models import (
    EtapaDeProvisionamento,
    FaseDaEtapa,
    Organizacao,
    StatusDaEtapa,
)
from apps.organizacoes.servicos.etapas_de_provisionamento import (
    ETAPAS_DE_ATIVACAO,
    ETAPAS_DE_PROVISIONAMENTO,
)
from apps.organizacoes.servicos.status import alterar_status_da_organizacao
from apps.organizacoes.tipos import StatusDaOrganizacao

logger = logging.getLogger(__name__)


def garantir_registros_das_etapas(organizacao, fase, etapas) -> None:
    """Cria (se não existirem) os registros de acompanhamento de cada etapa."""
    with no_schema_publico():
        for ordem, etapa in enumerate(etapas, start=1):
            EtapaDeProvisionamento.objects.get_or_create(
                organizacao=organizacao, fase=fase, codigo=etapa.codigo, defaults={"ordem": ordem}
            )


def executar_etapas(organizacao, fase, etapas) -> bool:
    """
    Executa as etapas em ordem, pulando as já concluídas (retomada idempotente).
    Registra início, fim, tentativas e erro de cada uma. Devolve False na primeira falha.
    """
    garantir_registros_das_etapas(organizacao, fase, etapas)
    for etapa in etapas:
        with no_schema_publico():
            registro = EtapaDeProvisionamento.objects.get(
                organizacao=organizacao, fase=fase, codigo=etapa.codigo
            )
            if registro.status == StatusDaEtapa.CONCLUIDA:
                continue
            registro.status = StatusDaEtapa.EM_EXECUCAO
            registro.tentativas += 1
            registro.iniciada_em = timezone.now()
            registro.finalizada_em = None
            registro.erro = ""
            registro.save()
        try:
            etapa.executar(organizacao, registro)
        except Exception as erro:  # noqa: BLE001 - toda falha deve ser registrada e tratada
            logger.exception("Falha na etapa %s da organização %s", etapa.codigo, organizacao.pk)
            with no_schema_publico():
                registro.status = StatusDaEtapa.FALHOU
                registro.erro = f"{type(erro).__name__}: {erro}"[:4000]
                registro.finalizada_em = timezone.now()
                registro.save()
            return False
        with no_schema_publico():
            registro.status = StatusDaEtapa.CONCLUIDA
            registro.finalizada_em = timezone.now()
            registro.save()
    return True


class ProvisionadorDeOrganizacao:
    """Provisiona uma organização recém-cadastrada: schema, domínio, gestor e demonstração."""

    def __init__(self, etapas=None):
        self.etapas = etapas if etapas is not None else ETAPAS_DE_PROVISIONAMENTO

    def provisionar(self, organizacao_id) -> bool:
        with no_schema_publico():
            organizacao = Organizacao.objects.get(pk=organizacao_id)

        if organizacao.status == StatusDaOrganizacao.FALHA_NO_PROVISIONAMENTO:
            alterar_status_da_organizacao(organizacao, StatusDaOrganizacao.PROVISIONANDO, "Nova tentativa de provisionamento")
        if organizacao.status != StatusDaOrganizacao.PROVISIONANDO:
            raise ValueError(f"A organização está em '{organizacao.status}', não em provisionamento.")

        if not executar_etapas(organizacao, FaseDaEtapa.PROVISIONAMENTO, self.etapas):
            alterar_status_da_organizacao(
                organizacao, StatusDaOrganizacao.FALHA_NO_PROVISIONAMENTO, "Falha em uma etapa do provisionamento"
            )
            return False

        with no_schema_publico():
            Organizacao.objects.filter(pk=organizacao.pk).update(
                demonstracao_expira_em=timezone.now() + timedelta(days=settings.DIAS_DE_VALIDADE_DA_DEMONSTRACAO)
            )
        alterar_status_da_organizacao(organizacao, StatusDaOrganizacao.DEMONSTRACAO, "Provisionamento concluído")
        return True


def garantir_registros_da_ativacao(organizacao) -> None:
    garantir_registros_das_etapas(organizacao, FaseDaEtapa.ATIVACAO, ETAPAS_DE_ATIVACAO)
