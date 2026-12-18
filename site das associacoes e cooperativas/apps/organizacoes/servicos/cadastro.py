from django.db import transaction

from apps.isolamento.contexto import no_schema_publico
from apps.organizacoes.models import Dominio, HistoricoDeStatusDaOrganizacao, Organizacao
from apps.organizacoes.nome_do_schema import gerar_nome_do_schema, gerar_subdominio
from apps.organizacoes.servicos.etapas_de_provisionamento import ETAPAS_DE_PROVISIONAMENTO
from apps.organizacoes.servicos.provisionamento import garantir_registros_das_etapas
from apps.organizacoes.models import FaseDaEtapa
from apps.organizacoes.tipos import StatusDaOrganizacao, TipoDeOrganizacao

TIPOS_CADASTRAVEIS = {TipoDeOrganizacao.ASSOCIACAO, TipoDeOrganizacao.COOPERATIVA}


def cadastrar_organizacao(*, nome, tipo, nome_do_gestor, email_do_gestor, responsavel=None) -> Organizacao:
    """
    ÚNICA porta de entrada para criar uma organização (Django Admin, futura rota de
    backoffice e futuro fluxo comercial chamam esta função; nunca SQL manual).

    Cria o registro em `public` com status PROVISIONANDO, as etapas de acompanhamento
    e agenda o provisionamento assíncrono (schema, domínio, gestor e demonstração).
    """
    if tipo not in TIPOS_CADASTRAVEIS:
        raise ValueError("Tipo de organização inválido para cadastro.")
    if not (nome or "").strip():
        raise ValueError("O nome da organização é obrigatório.")

    with no_schema_publico(), transaction.atomic():
        nome_do_schema = gerar_nome_do_schema(
            nome, lambda candidato: Organizacao.objects.filter(schema_name=candidato).exists()
        )
        subdominio = gerar_subdominio(
            nome,
            lambda candidato: (
                Organizacao.objects.filter(subdominio=candidato).exists()
                or Dominio.objects.filter(domain__startswith=f"{candidato}.").exists()
            ),
        )
        organizacao = Organizacao.objects.create(
            schema_name=nome_do_schema,
            nome=nome.strip(),
            subdominio=subdominio,
            tipo=tipo,
            status=StatusDaOrganizacao.PROVISIONANDO,
            nome_do_gestor_inicial=nome_do_gestor.strip(),
            email_do_gestor_inicial=email_do_gestor.strip().lower(),
        )
        HistoricoDeStatusDaOrganizacao.objects.create(
            organizacao=organizacao,
            status_anterior="",
            status_novo=StatusDaOrganizacao.PROVISIONANDO,
            motivo="Cadastro da organização",
            responsavel=responsavel,
        )
        garantir_registros_das_etapas(organizacao, FaseDaEtapa.PROVISIONAMENTO, ETAPAS_DE_PROVISIONAMENTO)

        from apps.organizacoes.tarefas import provisionar_organizacao

        transaction.on_commit(lambda: provisionar_organizacao.delay(organizacao.pk))
    return organizacao
