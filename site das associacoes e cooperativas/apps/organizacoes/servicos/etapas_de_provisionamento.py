"""
Etapas IDEMPOTENTES do provisionamento e da ativação de uma organização.

Cada etapa pode ser executada de novo com segurança (retomada após falha).
Uma interface mínima (`EtapaDoProvisionamento`) permite acrescentar etapas
novas sem alterar o executor (OCP), e qualquer etapa é substituível por
outra que respeite o contrato (LSP).
"""

from abc import ABC, abstractmethod

from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django_tenants.utils import schema_exists

from apps.acessos.models import PapelNaOrganizacao, VinculoComOrganizacao
from apps.isolamento.contexto import no_schema_da_organizacao, no_schema_publico
from apps.organizacoes.models import Dominio, EtapaDeProvisionamento, FaseDaEtapa
from apps.organizacoes.nome_do_schema import validar_nome_do_schema
from apps.organizacoes.servicos.dados_de_demonstracao import carregar_dados_de_demonstracao
from apps.organizacoes.tipos import StatusDaOrganizacao
from apps.usuarios.models import Usuario


class EtapaDoProvisionamento(ABC):
    codigo: str

    @abstractmethod
    def executar(self, organizacao, registro_da_etapa) -> None:
        ...


def _criar_schema_e_migrar(organizacao) -> None:
    """
    Cria o schema (se ainda não existir) e aplica as migrações dos apps de tenant. Idempotente.

    O schema é criado aqui, por SQL com o nome já validado, e NÃO por
    `Organizacao.create_schema(sync_schema=False)`: na biblioteca, `sync_schema=False`
    simplesmente não cria o schema (o `CREATE SCHEMA` fica dentro do `if sync_schema`).
    Sempre migra, o que cobre o caso de um schema criado numa tentativa anterior que falhou.
    """
    validar_nome_do_schema(organizacao.schema_name)
    with no_schema_publico():
        if not schema_exists(organizacao.schema_name):
            with connection.cursor() as cursor:
                cursor.execute(f"CREATE SCHEMA {connection.ops.quote_name(organizacao.schema_name)}")
        call_command(
            "migrate_schemas", tenant=True, schema_name=organizacao.schema_name,
            interactive=False, verbosity=0,
        )
        connection.set_schema_to_public()


class CriarSchemaEMigrar(EtapaDoProvisionamento):
    codigo = "criar_schema_e_migrar"

    def executar(self, organizacao, registro_da_etapa) -> None:
        _criar_schema_e_migrar(organizacao)


class CriarDominioDaOrganizacao(EtapaDoProvisionamento):
    codigo = "criar_dominio"

    def executar(self, organizacao, registro_da_etapa) -> None:
        nome_do_dominio = f"{organizacao.subdominio}.{settings.DOMINIO_BASE_DA_PLATAFORMA}"
        with no_schema_publico():
            dominio, _ = Dominio.objects.get_or_create(
                domain=nome_do_dominio, defaults={"tenant": organizacao, "is_primary": True}
            )
            if dominio.tenant_id != organizacao.pk:
                raise RuntimeError(f"O domínio {nome_do_dominio} pertence a outra organização.")


class CriarGestorInicial(EtapaDoProvisionamento):
    codigo = "criar_gestor_inicial"

    def executar(self, organizacao, registro_da_etapa) -> None:
        email = organizacao.email_do_gestor_inicial.strip().lower()
        if not email:
            raise ValueError("A organização não tem e-mail do gestor inicial.")
        with no_schema_publico():
            usuario, criado = Usuario.objects.get_or_create(
                username=email,
                defaults={"email": email, "first_name": organizacao.nome_do_gestor_inicial[:150]},
            )
            if criado:
                # A senha é definida pela equipe (fluxo de convite: pendência — ver docs/DECISOES_MULTITENANT.md).
                usuario.set_unusable_password()
                usuario.save(update_fields=["password"])
            VinculoComOrganizacao.objects.get_or_create(
                usuario=usuario, organizacao=organizacao,
                defaults={"papel": PapelNaOrganizacao.GESTOR, "ativo": True},
            )


class CarregarDadosDeDemonstracao(EtapaDoProvisionamento):
    codigo = "carregar_dados_de_demonstracao"

    def executar(self, organizacao, registro_da_etapa) -> None:
        carregar_dados_de_demonstracao(organizacao)


ETAPAS_DE_PROVISIONAMENTO = [
    CriarSchemaEMigrar(),
    CriarDominioDaOrganizacao(),
    CriarGestorInicial(),
    CarregarDadosDeDemonstracao(),
]


# ---------------------------------------------------------------------------
# Etapas da ATIVAÇÃO (demonstração -> ativa)
#
# Decisão: dados de demonstração NUNCA entram no ledger real. Ao ativar, o schema
# de demonstração é descartado e recriado limpo, preservando só a CONFIGURAÇÃO
# (planos de contribuição). O descarte só é permitido sob as guardas abaixo.
# ---------------------------------------------------------------------------
class DescarteNaoPermitidoErro(Exception):
    """Tentativa de descartar um schema que não é um ambiente de demonstração em ativação."""


def descartar_schema_de_demonstracao(organizacao) -> None:
    with no_schema_publico():
        organizacao.refresh_from_db()
        validar_nome_do_schema(organizacao.schema_name)
        if organizacao.status != StatusDaOrganizacao.ATIVANDO:
            raise DescarteNaoPermitidoErro("Só é possível descartar o schema durante a ativação.")
        if not organizacao.ambiente_atual_e_de_demonstracao:
            raise DescarteNaoPermitidoErro("O ambiente atual não é de demonstração: descarte proibido.")
        with connection.cursor() as cursor:
            cursor.execute(
                f"DROP SCHEMA IF EXISTS {connection.ops.quote_name(organizacao.schema_name)} CASCADE"
            )


class ExportarConfiguracaoDoAmbiente(EtapaDoProvisionamento):
    codigo = "exportar_configuracao"

    def executar(self, organizacao, registro_da_etapa) -> None:
        from apps.contribuicoes.exportacao import exportar_planos_de_contribuicao

        with no_schema_da_organizacao(organizacao):
            planos = exportar_planos_de_contribuicao()
        with no_schema_publico():
            registro_da_etapa.dados_da_etapa = {"planos_de_contribuicao": planos}
            registro_da_etapa.save(update_fields=["dados_da_etapa"])


class DescartarSchemaDeDemonstracao(EtapaDoProvisionamento):
    codigo = "descartar_schema_de_demonstracao"

    def executar(self, organizacao, registro_da_etapa) -> None:
        descartar_schema_de_demonstracao(organizacao)


class RecriarSchemaEMigrar(EtapaDoProvisionamento):
    codigo = "recriar_schema_e_migrar"

    def executar(self, organizacao, registro_da_etapa) -> None:
        _criar_schema_e_migrar(organizacao)


class ImportarConfiguracaoNoAmbienteLimpo(EtapaDoProvisionamento):
    codigo = "importar_configuracao"

    def executar(self, organizacao, registro_da_etapa) -> None:
        from apps.contribuicoes.exportacao import importar_planos_de_contribuicao

        with no_schema_publico():
            exportacao = EtapaDeProvisionamento.objects.get(
                organizacao=organizacao, fase=FaseDaEtapa.ATIVACAO, codigo=ExportarConfiguracaoDoAmbiente.codigo
            )
            planos = exportacao.dados_da_etapa.get("planos_de_contribuicao", [])
        with no_schema_da_organizacao(organizacao):
            importar_planos_de_contribuicao(planos)


ETAPAS_DE_ATIVACAO = [
    ExportarConfiguracaoDoAmbiente(),
    DescartarSchemaDeDemonstracao(),
    RecriarSchemaEMigrar(),
    ImportarConfiguracaoNoAmbienteLimpo(),
]
