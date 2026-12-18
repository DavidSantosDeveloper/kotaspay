# Infraestrutura compartilhada KotasPay

`infra_compartilhada/` é o ponto único de execução dos ambientes HML e produção
dos dois sites. Um Nginx recebe o tráfego público e roteia para os projetos
Django e para os arquivos no SeaweedFS. Um único PostgreSQL atende ambas as
aplicações por ambiente, em databases distintas. O Compose de desenvolvimento
não inicia aplicações; o Django roda no computador do desenvolvedor.

## Domínios, caminhos e fluxo

| Ambiente | Institucional | Associações e backoffice | Tenant por subdomínio |
|---|---|---|---|
| Dev | `http://localhost:8000/` (SQLite) | `http://localhost:8001/` | `http://<tenant>.localhost:8001/` ou `/org/<tenant>/` |
| HML | `https://kotaspay.com:8443/hml/` | `https://kotaspay.com:8443/app/hml/` e `/app/hml/admin/` | `https://<tenant>.app.kotaspay.com:8443/` ou `https://kotaspay.com:8443/app/hml/org/<tenant>/` |
| Produção | `https://kotaspay.com/` | `https://kotaspay.com/app/` e `/app/admin/` | `https://<tenant>.app.kotaspay.com/` ou `https://kotaspay.com/app/org/<tenant>/` |

`kotaspay.com` é o domínio primário. O `.com.br` é secundário e o Nginx
redireciona os domínios institucionais e de tenants `.com.br` para o `.com`,
mantendo o caminho. `www.kotaspay.com` permanece suportado.

Fluxos HTTP(S):

1. Navegador → portas públicas do Nginx: `8080/8443` em HML, `80/443` em prod.
2. Nginx → Django Institucional (`institucional:8000`) na raiz/HML `/hml`.
3. Nginx → Django Associações (`associacoes:8000`) em `/app` ou `/app/hml`;
   subdomínios wildcard de tenants chegam ao mesmo serviço preservando o Host.
4. Nginx serve os assets coletados dos volumes estáticos em prefixos próprios
   (`/hml/static/` e `/app/hml/static/` em HML), e encaminha somente
   `GET`/`HEAD` de objetos em `/files/...` ao SeaweedFS privado.
5. Os dois apps, workers e PostgreSQL compartilham rede privada de banco. Redis
   fica em uma rede interna separada. Não existe roteamento Nginx para eles.

## Portas e limites de exposição

| Serviço | Dev (host) | HML (host) | Prod (host) | Rede interna |
|---|---:|---:|---:|---:|
| Django Institucional | `8000` | não publicada | não publicada | `8000` |
| Django Associações | `8001` | não publicada | não publicada | `8000` |
| Nginx HTTP | — | `8080` | `80` | `80` |
| Nginx HTTPS | — | `8443` | `443` | `443` |
| PostgreSQL | `5434` (somente `127.0.0.1`, Associações) | não publicada | não publicada | `5432` |
| Redis | `6380` (somente `127.0.0.1`) | não publicada | não publicada | `6379` |
| SeaweedFS S3/Master | desativado | não publicada | não publicada | `8333` / `9333` |

No desenvolvimento, o banco do Institucional continua sendo o SQLite do projeto:
`kotaspay_site/db.sqlite3`. PostgreSQL só é usado pelo projeto de Associações,
no container `db_associacoes`, com porta local `5434` (ajustável no
`.env.dev`). Os processos Django e o Nginx não são containers de dev e o
SeaweedFS não é iniciado.

HML e produção usam **um único serviço PostgreSQL** (`db`) e um volume de dados
por ambiente. Dentro do servidor a porta é sempre `5432`, sem publicar porta no
host. O script de inicialização cria databases `kotaspay_site[_hml]` e
`kotaspay_plataforma[_hml]`, além de papéis separados para o site, aplicação e
migrações. Os dois ambientes têm redes/volumes Compose independentes.

O Nginx não publica nem encaminha acesso ao PostgreSQL, Redis, SeaweedFS S3
ou Master. Não abra as portas internas `5432`, `6379`, `8333` ou `9333` no
firewall. O admin é acessível somente pela rota do site de Associações através
do Nginx e continua protegido pela autenticação do Django.

## Pré-requisitos

- Docker Engine ativo e Docker Compose v2.
- Dev: Python/dependências dos projetos. Docker é necessário somente para
  PostgreSQL de Associações e Redis.
- HML local: OpenSSL e navegador. Os nomes `*.localhost` resolvem localmente.
- HML/produção em servidor: DNS, certificados TLS válidos cobrindo os domínios
  `.com`/`.com.br` e o wildcard `*.app` de ambos; segredos fora do Git.

## Dev: montar, testar e desmontar

O compose de dev só contém PostgreSQL para Associações e Redis:

```bash
cd infra_compartilhada
cp .env.dev.example .env.dev
docker compose --env-file .env.dev -f compose.dev.yml config --quiet
docker compose --env-file .env.dev -f compose.dev.yml up -d
docker compose --env-file .env.dev -f compose.dev.yml ps
```

Configure o `.env` de Associações com:

```env
DATABASE_URL=postgres://kotaspay:kotaspay_dev@localhost:5434/kotaspay_plataforma
CELERY_BROKER_URL=redis://localhost:6380/0
USAR_STORAGE_S3_OU_SEAWEEDFS=False
```

No `.env` do Institucional mantenha `DATABASE_URL=sqlite:///db.sqlite3` e
`USAR_STORAGE_S3_OU_SEAWEEDFS=False`. Instale dependências e migre/rode cada
servidor Django conforme os respectivos READMEs: Institucional em `8000`,
Associações em `8001`. Para acesso por subdomínio local, use
`<tenant>.localhost`; o middleware de roteamento por caminho mantém `/org/...`.

Teste PostgreSQL e Redis antes dos servidores:

```bash
docker compose --env-file .env.dev -f compose.dev.yml exec db_associacoes \
  pg_isready -U kotaspay -d kotaspay_plataforma
docker compose --env-file .env.dev -f compose.dev.yml exec redis redis-cli ping
```

Desmonte sem apagar os dados:

```bash
docker compose --env-file .env.dev -f compose.dev.yml down
```

Não use `down -v` salvo se quiser apagar deliberadamente o volume local.

## HML: montar com `/hml` e `/app/hml`

1. Para HML no servidor, copie `.env.hml.example` para `.env.hml`: usa os
   domínios primários `.com`, o secundário `.com.br`, portas HTTP/HTTPS
   `8080/8443`, Institucional `/hml` e Associações `/app/hml`. Configure as
   credenciais, instale certificados válidos e libere somente `8080/8443`.
2. Para testar HML apenas nesta máquina, copie `.env.hml.local.example` para
   `.env.hml`; usa bind `127.0.0.1` e hosts `.localhost`. Crie um certificado
   autoassinado **somente de teste** (não o use em servidores):

   ```bash
   cp .env.hml.local.example .env.hml
   mkdir -p certs
   openssl req -x509 -nodes -days 30 -newkey rsa:2048 \
     -keyout certs/privkey.pem -out certs/fullchain.pem \
     -subj '/CN=kotaspay.localhost' \
     -addext 'subjectAltName=DNS:kotaspay.localhost,DNS:www.kotaspay.localhost,DNS:app.kotaspay.localhost,DNS:*.app.kotaspay.localhost,DNS:kotaspay.com.br,DNS:www.kotaspay.com.br,DNS:app.kotaspay.com.br,DNS:*.app.kotaspay.com.br'
   ```

3. Suba e valide:

   ```bash
   docker compose --env-file .env.hml -f compose.yml config --quiet
   docker compose --env-file .env.hml -f compose.yml up --build -d
   docker compose --env-file .env.hml -f compose.yml ps
   docker compose --env-file .env.hml -f compose.yml exec nginx nginx -t
   docker compose --env-file .env.hml -f compose.yml logs --tail=100 db nginx seaweedfs
   ```

4. Abra no browser: `https://kotaspay.localhost:8443/hml/`,
   `https://kotaspay.localhost:8443/app/hml/` (redireciona ao Admin) e
   `https://kotaspay.localhost:8443/app/hml/saude/`. Aceite o aviso do
   certificado local. Valide tenant também nos formatos
   `https://<tenant>.app.kotaspay.localhost:8443/` e
   `https://kotaspay.localhost:8443/app/hml/org/<tenant>/`.

O modo por sufixo usa o Host wildcard do tenant e serve os links no root desse
host; o modo por caminho retira `/app/hml` no Nginx e o middleware restaura esse
prefixo para links/redirects. Assim, os dois modos permanecem válidos sem
misturar o schema do tenant. Para desligar HML sem apagar volumes:

```bash
docker compose --env-file .env.hml -f compose.yml down
```

## Produção: montar sem prefixo

1. Copie `.env.prod.example` para `.env.prod`, substitua todos os
   `REPLACE_*`, domínios, URLs, senhas e usuários. Use `chmod 600 .env.prod`.
   O arquivo não é versionado.
2. Instale certificados válidos como `certs/fullchain.pem` e `certs/privkey.pem`.
   Eles precisam cobrir `kotaspay.com`, `www.kotaspay.com`, os hosts
   `*.app.kotaspay.com` e os nomes `.com.br` equivalentes, incluindo o
   wildcard de tenant `.app.kotaspay.com.br` (pois os clientes TLS chegam
   antes de o Nginx poder redirecionar o domínio secundário).
3. Configure DNS para os domínios primários `.com`, os secundários `.com.br` e
   os wildcards `*.app.kotaspay.com` e `*.app.kotaspay.com.br`; firewalls
   públicos só liberam `80/443`.
4. Valide o compose e suba o banco, Redis e SeaweedFS:

   ```bash
   docker compose --env-file .env.prod -f compose.yml config --quiet
   docker compose --env-file .env.prod -f compose.yml up -d db redis seaweedfs
   docker compose --env-file .env.prod -f compose.yml ps
   ```

   O script de criação de roles/databases roda automaticamente apenas na
   inicialização de um **volume PostgreSQL vazio**; ele instala os papéis
   equivalentes aos descritos em
   `site das associacoes e cooperativas/infraestrutura/banco/01_papeis_e_permissoes.sql`.
   Não execute aquele SQL em seguida num banco recém-inicializado, pois tentaria
   recriar roles/databases existentes. Em volumes existentes, faça backup e
   valide/ajuste os papéis manualmente; alterar variáveis no `.env` não muda
   senhas em roles já criados.

5. Migre os schemas da Plataforma conforme
   `site das associacoes e cooperativas/docs/RUNBOOK_DE_MIGRACOES.md`, usando
   `DATABASE_URL_MIGRACOES`. Depois suba as aplicações e Nginx:

   ```bash
   docker compose --env-file .env.prod -f compose.yml run --rm \
     --entrypoint sh associacoes -c \
     'DATABASE_URL="$DATABASE_URL_MIGRACOES" python manage.py migrar_schemas_em_ondas &&
      DATABASE_URL="$DATABASE_URL_MIGRACOES" python manage.py preparar_tenant_publico'
   docker compose --env-file .env.prod -f compose.yml up --build -d
   docker compose --env-file .env.prod -f compose.yml exec nginx nginx -t
   docker compose --env-file .env.prod -f compose.yml ps
   ```

6. Confirme no browser `https://kotaspay.com/`,
   `https://kotaspay.com/app/admin/` e
   `https://kotaspay.com/app/saude/`. Teste tenant em
   `https://<tenant>.app.kotaspay.com/` e
   `https://kotaspay.com/app/org/<tenant>/`.

O `.com.br` só é alias de redirecionamento para o `.com`; o certificado ainda
precisa cobrir os nomes `.com.br` antes que o redirect HTTPS possa ocorrer.
Desmonte preservando os dados com `docker compose --env-file .env.prod -f
compose.yml down`; não use `down -v` em produção.

## Validar clientes, assets, arquivos e isolamento

Faça os testes de preferência em outro computador/rede cliente. Em HML local,
`curl --resolve` simula um cliente que envia o Host correto sem editar DNS:

```bash
curl -kI --resolve kotaspay.localhost:8443:127.0.0.1 \
  https://kotaspay.localhost:8443/hml/
curl -kI --resolve kotaspay.localhost:8443:127.0.0.1 \
  https://kotaspay.localhost:8443/app/hml/
curl -kI --resolve kotaspay.localhost:8443:127.0.0.1 \
  https://kotaspay.localhost:8443/app/hml/admin/login/
curl -k --resolve kotaspay.localhost:8443:127.0.0.1 \
  https://kotaspay.localhost:8443/app/hml/saude/
curl -kI --resolve kotaspay.com.br:8443:127.0.0.1 \
  https://kotaspay.com.br:8443/hml/
```

O último request deve redirecionar para o domínio `.com`. Confirme também no
browser que estilos, JS, imagens, fontes e logos carregam sem 404/500. Assets
estáticos vêm do volume coletado e são servidos pelo Nginx. Uploads geram URL
do domínio público no caminho `/files/...`; o navegador fala com Nginx, não
diretamente com SeaweedFS.

Em cada domínio público de arquivos, um objeto existente deve aceitar `GET` e
`HEAD`; listagem de bucket, URL com query string e métodos de escrita devem
falhar. Um upload novo pode ser usado para conferir a URL e removido em seguida.
`SeaweedFS` usa ACL de leitura pública em objetos; as rotas do Nginx limitam a
leitura aos prefixos e buckets cadastrados.

Confirme portas expostas:

```bash
docker compose --env-file .env.hml -f compose.yml port nginx 80
docker compose --env-file .env.hml -f compose.yml port nginx 443
docker compose --env-file .env.hml -f compose.yml port db 5432
docker compose --env-file .env.hml -f compose.yml port redis 6379
docker compose --env-file .env.hml -f compose.yml port seaweedfs 8333
```

Somente as portas do Nginx devem retornar mapeamentos. Repita com `.env.prod`.
