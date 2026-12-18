-- =============================================================================
-- Papéis do PostgreSQL da Plataforma KotasPay (execute UMA vez, como superusuário).
--
-- kotaspay_migracoes : dono das tabelas e dos schemas; roda migrate_schemas. Nunca usado em runtime.
-- kotaspay_aplicacao : usado pela aplicação (DATABASE_URL). NÃO é dono, NÃO é superusuário,
--                      NÃO ignora RLS. Não recebe UPDATE/DELETE/TRUNCATE no ledger (a migração
--                      protecao_do_ledger faz esse REVOKE em cada schema de tenant).
--
-- Troque as senhas e o nome do banco antes de executar.
-- =============================================================================

CREATE ROLE kotaspay_migracoes LOGIN PASSWORD 'TROQUE_ESTA_SENHA_MIGRACOES' NOSUPERUSER NOBYPASSRLS;
CREATE ROLE kotaspay_aplicacao LOGIN PASSWORD 'TROQUE_ESTA_SENHA_APLICACAO' NOSUPERUSER NOBYPASSRLS;

-- Sem schema tenant definido, a aplicação só enxerga `public` (que não tem dados de tenant).
ALTER ROLE kotaspay_aplicacao SET search_path = public;

CREATE DATABASE kotaspay_plataforma OWNER kotaspay_migracoes;
\connect kotaspay_plataforma

-- O schema public pertence ao papel de migrações; a aplicação só usa.
ALTER SCHEMA public OWNER TO kotaspay_migracoes;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO kotaspay_aplicacao;

-- Tudo que o papel de migrações criar (em QUALQUER schema, inclusive os de tenants criados no futuro)
-- recebe automaticamente os privilégios mínimos para a aplicação.
ALTER DEFAULT PRIVILEGES FOR ROLE kotaspay_migracoes
    GRANT USAGE ON SCHEMAS TO kotaspay_aplicacao;
ALTER DEFAULT PRIVILEGES FOR ROLE kotaspay_migracoes
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO kotaspay_aplicacao;
ALTER DEFAULT PRIVILEGES FOR ROLE kotaspay_migracoes
    GRANT USAGE, SELECT ON SEQUENCES TO kotaspay_aplicacao;
-- (TRUNCATE propositalmente NÃO é concedido.)

-- IMPORTANTE: CREATE SCHEMA e migrações DEVEM rodar com o papel kotaspay_migracoes.
--   * deploy/entrypoint: DATABASE_URL_MIGRACOES (migrar_schemas_em_ondas, preparar_tenant_publico);
--   * provisionamento/ativação disparados pela aplicação: fila "provisionamento", atendida pelo
--     serviço `worker_provisionamento` (docker-compose.yml), que usa DATABASE_URL_MIGRACOES.
