"""
Proteção do ledger NO BANCO (por schema de tenant).

- Função + triggers que recusam UPDATE, DELETE e TRUNCATE em `financeiro_lancamentofinanceiro`
  (valem até para o dono da tabela; só um superusuário/dono desligando o trigger as contorna,
  por isso a aplicação conecta com um papel que NÃO é dono — ver infraestrutura/banco/).
- Revoga UPDATE/DELETE/TRUNCATE do papel da aplicação, se esse papel existir.

Esta migração vive em um app próprio com dependência `__first__` do app `financeiro`:
assim ela roda depois da criação da tabela, sem depender do nome gerado pelo makemigrations.
Cada schema de tenant recebe a sua própria função e seus triggers (nada depende do schema público).
"""

from django.db import migrations

TABELA = "financeiro_lancamentofinanceiro"

CRIAR = [
    """
    CREATE OR REPLACE FUNCTION ledger_bloquear_alteracao() RETURNS trigger
    LANGUAGE plpgsql AS $$
    BEGIN
        RAISE EXCEPTION 'Lançamentos financeiros são imutáveis (% em %.%)',
            TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME
            USING ERRCODE = 'integrity_constraint_violation';
    END;
    $$
    """,
    f"DROP TRIGGER IF EXISTS ledger_imutavel_por_linha ON {TABELA}",
    f"""
    CREATE TRIGGER ledger_imutavel_por_linha
        BEFORE UPDATE OR DELETE ON {TABELA}
        FOR EACH ROW EXECUTE FUNCTION ledger_bloquear_alteracao()
    """,
    f"DROP TRIGGER IF EXISTS ledger_imutavel_contra_truncate ON {TABELA}",
    f"""
    CREATE TRIGGER ledger_imutavel_contra_truncate
        BEFORE TRUNCATE ON {TABELA}
        FOR EACH STATEMENT EXECUTE FUNCTION ledger_bloquear_alteracao()
    """,
    f"""
    DO $$
    BEGIN
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'kotaspay_aplicacao') THEN
            EXECUTE format(
                'REVOKE UPDATE, DELETE, TRUNCATE ON %I.{TABELA} FROM kotaspay_aplicacao',
                current_schema()
            );
        END IF;
    END
    $$
    """,
]

REVERTER = [
    f"DROP TRIGGER IF EXISTS ledger_imutavel_contra_truncate ON {TABELA}",
    f"DROP TRIGGER IF EXISTS ledger_imutavel_por_linha ON {TABELA}",
    "DROP FUNCTION IF EXISTS ledger_bloquear_alteracao()",
]


class Migration(migrations.Migration):
    dependencies = [("financeiro", "__first__")]

    operations = [migrations.RunSQL(sql=CRIAR, reverse_sql=REVERTER)]
