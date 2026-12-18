"""View SQL para acompanhar o status e o provisionamento de TODAS as organizações (consulta direta no banco)."""

from django.db import migrations

CRIAR = """
CREATE OR REPLACE VIEW situacao_das_organizacoes AS
SELECT
    o.id,
    o.nome,
    o.tipo,
    o.status,
    o.schema_name,
    o.ambiente_atual_e_de_demonstracao,
    o.status_atualizado_em,
    o.demonstracao_expira_em,
    o.contrato_confirmado_em,
    d.domain AS dominio_principal,
    (SELECT count(*) FROM organizacoes_etapadeprovisionamento e WHERE e.organizacao_id = o.id) AS etapas_total,
    (SELECT count(*) FROM organizacoes_etapadeprovisionamento e
        WHERE e.organizacao_id = o.id AND e.status = 'concluida') AS etapas_concluidas,
    (SELECT count(*) FROM organizacoes_etapadeprovisionamento e
        WHERE e.organizacao_id = o.id AND e.status = 'falhou') AS etapas_com_falha,
    (SELECT e.erro FROM organizacoes_etapadeprovisionamento e
        WHERE e.organizacao_id = o.id AND e.status = 'falhou'
        ORDER BY e.finalizada_em DESC NULLS LAST LIMIT 1) AS ultimo_erro
FROM organizacoes_organizacao o
LEFT JOIN organizacoes_dominio d ON d.tenant_id = o.id AND d.is_primary
WHERE o.tipo <> 'plataforma'
"""


class Migration(migrations.Migration):
    # A view usa colunas criadas na SEGUNDA migração de `organizacoes` (o makemigrations separa a FK
    # `tenant` de Dominio e `organizacao` de EtapaDeProvisionamento em 0002_initial). Por isso a
    # dependência é pela migração final, e não por `__first__`. Se `organizacoes` ganhar migrações que
    # alterem estas tabelas, crie uma nova migração de `visoes_sql` recriando a view (DROP VIEW + CREATE).
    dependencies = [("organizacoes", "0002_initial")]

    operations = [
        migrations.RunSQL(sql=[CRIAR], reverse_sql=["DROP VIEW IF EXISTS situacao_das_organizacoes"])
    ]