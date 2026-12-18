#!/bin/sh
set -eu

psql \
    --username "$POSTGRES_USER" \
    --dbname "$POSTGRES_DB" \
    --set=site_user="$POSTGRES_INSTITUCIONAL_USER" \
    --set=site_password="$POSTGRES_INSTITUCIONAL_PASSWORD" \
    --set=site_db="$POSTGRES_INSTITUCIONAL_DB" \
    --set=app_user="$POSTGRES_ASSOCIACOES_USER" \
    --set=app_password="$POSTGRES_ASSOCIACOES_PASSWORD" \
    --set=migrations_user="$POSTGRES_MIGRACOES_USER" \
    --set=migrations_password="$POSTGRES_MIGRACOES_PASSWORD" \
    --set=app_db="$POSTGRES_ASSOCIACOES_DB" <<'SQL'
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOBYPASSRLS', :'site_user', :'site_password') \gexec
SELECT format('CREATE DATABASE %I OWNER %I', :'site_db', :'site_user') \gexec

SELECT format('CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOBYPASSRLS', :'migrations_user', :'migrations_password') \gexec
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOBYPASSRLS', :'app_user', :'app_password') \gexec
SELECT format('ALTER ROLE %I SET search_path = public', :'app_user') \gexec
SELECT format('CREATE DATABASE %I OWNER %I', :'app_db', :'migrations_user') \gexec
SQL

psql \
    --username "$POSTGRES_USER" \
    --dbname "$POSTGRES_ASSOCIACOES_DB" \
    --set=app_user="$POSTGRES_ASSOCIACOES_USER" \
    --set=migrations_user="$POSTGRES_MIGRACOES_USER" <<'SQL'
ALTER SCHEMA public OWNER TO :"migrations_user";
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO :"app_user";

ALTER DEFAULT PRIVILEGES FOR ROLE :"migrations_user"
    GRANT USAGE ON SCHEMAS TO :"app_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migrations_user"
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"app_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migrations_user"
    GRANT USAGE, SELECT ON SEQUENCES TO :"app_user";
SQL
