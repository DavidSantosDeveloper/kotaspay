"""
Leitura da ESTRUTURA física de cada schema de tenant, para detectar divergência
(drift) entre schemas e a ausência das proteções do ledger.
"""

from collections import Counter

from django.apps import apps
from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django_tenants.utils import get_public_schema_name, schema_context

TABELA_DO_LEDGER = "financeiro_lancamentofinanceiro"
TRIGGERS_OBRIGATORIOS_DO_LEDGER = {"ledger_imutavel_por_linha", "ledger_imutavel_contra_truncate"}


def assinatura_da_estrutura(nome_do_schema: str) -> frozenset:
    """Conjunto canônico de colunas, índices, constraints e triggers do schema."""
    itens = set()
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT table_name, column_name, data_type, is_nullable "
            "FROM information_schema.columns WHERE table_schema = %s",
            [nome_do_schema],
        )
        itens.update(("coluna",) + tuple(linha) for linha in cursor.fetchall())

        cursor.execute(
            "SELECT tablename, indexname FROM pg_indexes WHERE schemaname = %s", [nome_do_schema]
        )
        itens.update(("indice",) + tuple(linha) for linha in cursor.fetchall())

        cursor.execute(
            "SELECT table_name, constraint_name, constraint_type "
            "FROM information_schema.table_constraints WHERE table_schema = %s",
            [nome_do_schema],
        )
        # Constraints NOT NULL aparecem com nome contendo OIDs (diferem por schema): ignorar.
        itens.update(
            ("constraint",) + tuple(linha)
            for linha in cursor.fetchall()
            if not linha[1].endswith("_not_null")
        )

        cursor.execute(
            "SELECT event_object_table, trigger_name, event_manipulation, action_timing "
            "FROM information_schema.triggers WHERE trigger_schema = %s",
            [nome_do_schema],
        )
        itens.update(("trigger",) + tuple(linha) for linha in cursor.fetchall())
    return frozenset(itens)


def schemas_divergentes(assinaturas: dict) -> dict:
    """Dado {schema: assinatura}, devolve {schema: diferença} para os que fogem da maioria."""
    if not assinaturas:
        return {}
    contagem = Counter(assinaturas.values())
    padrao, _ = contagem.most_common(1)[0]
    return {
        schema: sorted(map(str, assinatura ^ padrao))
        for schema, assinatura in assinaturas.items()
        if assinatura != padrao
    }


def triggers_do_ledger_ausentes(nome_do_schema: str) -> set:
    # Usa pg_trigger em vez de information_schema.triggers porque o padrão SQL
    # omite triggers BEFORE TRUNCATE (como `ledger_imutavel_contra_truncate`).
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT t.tgname
            FROM pg_trigger t
            JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = %s
              AND c.relname = %s
              AND NOT t.tgisinternal
            """,
            [nome_do_schema, TABELA_DO_LEDGER],
        )
        presentes = {linha[0] for linha in cursor.fetchall()}
    return TRIGGERS_OBRIGATORIOS_DO_LEDGER - presentes


def _rotulos_dos_apps_do_tenant() -> set:
    return {apps.get_containing_app_config(nome).label for nome in settings.TENANT_APPS}


def migracoes_pendentes_do_schema(nome_do_schema: str) -> list:
    """Migrações de apps de tenant que ainda não foram aplicadas no schema."""
    if nome_do_schema == get_public_schema_name():
        raise ValueError("Use apenas com schemas de tenant.")
    rotulos = _rotulos_dos_apps_do_tenant()
    with schema_context(nome_do_schema):
        executor = MigrationExecutor(connection)
        alvos = [no for no in executor.loader.graph.leaf_nodes() if no[0] in rotulos]
        plano = executor.migration_plan(alvos)
    return [f"{migracao.app_label}.{migracao.name}" for migracao, _ in plano]
