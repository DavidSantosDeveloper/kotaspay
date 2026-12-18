

## Primeiros passos
```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements/desenvolvimento.txt

# Em desenvolvimento, apenas PostgreSQL e Redis são containers; Django e
# armazenamento de arquivos rodam no host (SeaweedFS fica desativado).
# O compose compartilhado publica o PostgreSQL de Associações em localhost:5434
# e Redis em localhost:6380; use essas portas no .env do Django.
cd ../infra_compartilhada
cp .env.dev.example .env.dev
docker compose --env-file .env.dev -f compose.dev.yml up -d
cd "../site das associacoes e cooperativas"
cp .env.example .env     # configure SECRET_KEY e DATABASE_URL para localhost:5434

# 1) Sanidade do projeto
python manage.py check

# 2) Confira que as migrações versionadas correspondem aos models
python manage.py makemigrations --check

# 3) Banco
python manage.py migrate_schemas --shared
python manage.py preparar_tenant_publico         # registra o schema público + domínio base
# defina DJANGO_SUPERUSER_USERNAME/EMAIL/PASSWORD no .env e rode:
python manage.py criar_superusuario_do_env       # superusuário do backoffice (idempotente, lê do .env)

# 4) Rodar
python manage.py runserver 8001
#  backoffice: http://localhost:8001/admin/   (cadastre uma organização; o provisionamento roda na hora em dev)
#  página pública: http://<subdominio>.localhost:8001/
#  login:          http://<subdominio>.localhost:8001/entrar/
#  painel:         http://<subdominio>.localhost:8001/painel/

# 5) Testes (PostgreSQL real)
python manage.py test --settings=config.settings.testes
python manage.py verificar_estrutura_dos_schemas
python manage.py verificar_versao_dos_schemas
```
Gere novas migrações apenas quando alterar models; revise-as e versione-as junto
com a mudança correspondente.

## Comandos úteis
| Comando | Para quê |
|---|---|
| `criar_superusuario_do_env [--atualizar-senha]` | Cria o superusuário do backoffice a partir do `.env` (idempotente) |
| `provisionar_organizacao --nome … --tipo associacao\|cooperativa --gestor-nome … --gestor-email …` | Cadastra e provisiona (ou `--retomar ID`) |
| `migrar_schemas_em_ondas` | Deploy de migrações (compartilhado → canários → ondas) |
| `verificar_versao_dos_schemas` / `verificar_estrutura_dos_schemas` | Migrações pendentes / *drift* e triggers do ledger |
| `coletar_resumos [--data]` / `verificar_resumos [--data]` | Consolidação e conferência com o ledger |
| SQL: `SELECT * FROM situacao_das_organizacoes;` | Status e provisionamento de todas as organizações |

## Docker (homologação)
Homologação e produção são compostas em `infra_compartilhada/compose.yml`. O
Nginx é a única entrada pública; apps, PostgreSQL, Redis e SeaweedFS não expõem
portas diretamente. Em HML o institucional usa `/hml` e a plataforma `/app/hml`;
em produção o institucional responde na raiz e a plataforma em `/app`.
Consulte [o guia de infraestrutura compartilhada](../infra_compartilhada/README.md)
para configurar, subir, verificar e desmontar cada ambiente. Em produção use
os dois papéis de banco (`infraestrutura/banco/01_papeis_e_permissoes.sql`) e
`EXECUTAR_MIGRACOES_NO_START=False`.

## Estrutura
```
BRIEFING_PARA_DESENVOLVIMENTO_DO_SITE.docx   ideia de negócio (fonte primária)
Identidade visual.docx                       marca
config/                settings (base, desenvolvimento, homologacao, producao, testes), urls (tenant) e urls_publico, celery
apps/                  usuarios · organizacoes · acessos · planos_da_plataforma · consolidacao · webhooks_de_pagamento ·
                       isolamento · visoes_sql · associados · contribuicoes · pagamentos · financeiro · protecao_do_ledger · painel
infraestrutura/banco/  papéis e permissões do PostgreSQL
docs/                  contexto, decisões, convenções, runbook, testes, roadmap
templates/ static/     base, cabeçalho, tokens de design e logos (reaproveitados do site)
Dockerfile · entrypoint.sh · requirements/
```
