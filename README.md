# KotasPay — Guia de execução

Este guia reúne a inicialização dos projetos e da infraestrutura compartilhada.
Siga a seção do ambiente desejado: desenvolvimento, homologação ou produção.

## Projetos

| Pasta | Aplicação | Banco em desenvolvimento |
|---|---|---|
| `infra_compartilhada/` | PostgreSQL, Redis e Nginx dos ambientes | PostgreSQL de Associações e Redis local |
| `kotaspay_site/` | Site institucional e blog | SQLite |
| `site das associacoes e cooperativas/` | Plataforma financeira multi-tenant | PostgreSQL |

Em HML e produção, os dois projetos Django rodam em containers. O Nginx é a
única entrada pública: encaminha as requisições para os projetos e serve os
arquivos estáticos e uploads. PostgreSQL, Redis e SeaweedFS ficam sem portas
públicas.

## Endereços e portas

| Ambiente | Site institucional | Plataforma e administração |
|---|---|---|
| Desenvolvimento | `http://localhost:8000/` | `http://localhost:8001/` |
| HML local | `https://kotaspay.localhost:8443/hml/` | `https://kotaspay.localhost:8443/app/hml/` |
| HML no servidor | `https://kotaspay.com:8443/hml/` | `https://kotaspay.com:8443/app/hml/` |
| Produção | `https://kotaspay.com/` | `https://kotaspay.com/app/` |

O endereço `/app/...` leva ao Admin da plataforma e requer autenticação Django.
O endpoint `/app/.../saude/` informa o estado básico da aplicação.

Em HML e produção, tenants podem ser acessados pelo subdomínio
`<tenant>.app.kotaspay.com` ou pelo caminho `/app/.../org/<tenant>/`. Em HML
local, o endereço do subdomínio inclui a porta `8443`. O domínio `.com.br`
redireciona para o correspondente `.com`, preservando o caminho.

### Containers e portas por ambiente

Em desenvolvimento, os processos Django rodam diretamente no computador: não
há containers para os dois sites. Em HML e produção, o Compose cria containers
para os sites, serviços de apoio e Nginx. Os nomes abaixo seguem o formato
`<projeto>-<serviço>-1`, gerado pelo Docker Compose.

| Ambiente | Projeto Compose | Containers dos sites | Entrada pública no host |
|---|---|---|---|
| Desenvolvimento | `kotaspay-dev` | Nenhum; Django Institucional e Associações rodam no host | Aplicações: `localhost:8000` e `localhost:8001`; dependências somente em loopback |
| HML local | `kotaspay-hml-local` | `kotaspay-hml-local-institucional-1`, `kotaspay-hml-local-associacoes-1` | Nginx: `127.0.0.1:8080` e `127.0.0.1:8443` |
| HML servidor | `kotaspay-hml` | `kotaspay-hml-institucional-1`, `kotaspay-hml-associacoes-1` | Nginx: `0.0.0.0:8080` e `0.0.0.0:8443` |
| Produção | `kotaspay-prod` | `kotaspay-prod-institucional-1`, `kotaspay-prod-associacoes-1` | Nginx: `0.0.0.0:80` e `0.0.0.0:443` |

O nome completo de cada container pode variar com versão/configuração do
Compose, mas o nome do serviço é estável e deve ser usado nos comandos
`docker compose exec`, `logs` e `ps`.

| Serviço Compose | Nome típico do container | Porta dentro do container | Porta publicada no host |
|---|---|---:|---|
| `institucional` | `<projeto>-institucional-1` | `8000/tcp` | Dev: processo local `8000`; HML/prod: não publicada |
| `associacoes` | `<projeto>-associacoes-1` | `8000/tcp` | Dev: processo local `8001`; HML/prod: não publicada |
| `nginx` | `<projeto>-nginx-1` | `80/tcp`, `443/tcp` | HML: `8080→80`, `8443→443`; produção: `80→80`, `443→443` |
| `db` (HML/prod) | `<projeto>-db-1` | PostgreSQL `5432/tcp` | Nenhuma |
| `db_associacoes` (dev) | `kotaspay-dev-db_associacoes-1` | PostgreSQL `5432/tcp` | `127.0.0.1:5434→5432` |
| `redis` | `<projeto>-redis-1` | Redis `6379/tcp` | Dev: `127.0.0.1:6380→6379`; HML/prod: nenhuma |
| `seaweedfs` | `<projeto>-seaweedfs-1` | S3 `8333/tcp`; master `9333/tcp` | Nenhuma |
| `worker` | `<projeto>-worker-1` | Sem porta HTTP | Nenhuma |
| `worker_provisionamento` | `<projeto>-worker_provisionamento-1` | Sem porta HTTP | Nenhuma |
| `beat` | `<projeto>-beat-1` | Sem porta HTTP | Nenhuma |
| `preparar_buckets` | `<projeto>-preparar_buckets-1` | Sem porta HTTP; tarefa de inicialização | Executa e encerra após preparar os buckets |

`→` indica encaminhamento da porta do host para a porta interna do container.
Os serviços internos comunicam-se pela rede Docker; a porta interna não é uma
porta acessível diretamente pelo navegador. PostgreSQL, Redis e SeaweedFS não
devem ser publicados no host nem liberados no firewall. Os clientes chegam ao
Nginx, que encaminha `/` ou `/hml` ao Institucional, `/app` ou `/app/hml` à
Plataforma e `/files/...` ao storage privado.

### Fluxo de funcionamento

| Ambiente | Caminho da requisição | Aplicações e dados |
|---|---|---|
| Desenvolvimento | Navegador → processos Django no host (`8000` Institucional; `8001` Associações) | Institucional usa SQLite local. Associações usa PostgreSQL `localhost:5434` e Redis `localhost:6380`, ambos em containers locais. SeaweedFS e Nginx não iniciam. |
| HML local | Navegador → Nginx local (`8443`, TLS de teste) → Django na rede Docker | Institucional em `/hml`; Associações em `/app/hml`. Um PostgreSQL containerizado tem databases separadas; Redis e SeaweedFS são privados. O bind do Nginx é `127.0.0.1`. |
| HML servidor | Navegador externo → Nginx (`8080/8443`) → Django na rede Docker | Mesmo roteamento de HML local, mas o Nginx escuta no host. TLS usa certificado válido; banco, Redis, storage e apps não publicam portas. |
| Produção | Navegador externo → Nginx (`80/443`) → Django na rede Docker | Institucional na raiz; Associações em `/app`. Um PostgreSQL por ambiente contém databases separadas; Redis e SeaweedFS ficam privados. |

Em HML/produção, os workers recebem tarefas da fila Redis e usam o banco para
processar trabalhos e provisionamento de tenants. O container `beat` agenda as
tarefas periódicas. O Nginx serve os estáticos coletados e encaminha arquivos
públicos pelo caminho `/files/...`; o navegador não acessa diretamente os
serviços internos.

## Desenvolvimento

Em desenvolvimento, apenas as dependências locais de Associações podem usar
containers. O site institucional usa SQLite e roda diretamente no computador.

### 1. Subir as dependências de Associações

Abra um terminal na pasta principal deste guia:

```bash
cd infra_compartilhada
cp -n .env.dev.example .env.dev
docker compose --env-file .env.dev -f compose.dev.yml config --quiet
docker compose --env-file .env.dev -f compose.dev.yml up -d
docker compose --env-file .env.dev -f compose.dev.yml ps
```

O PostgreSQL fica disponível em `localhost:5434` e o Redis em
`localhost:6380`. Confirme que ambos responderam:

```bash
docker compose --env-file .env.dev -f compose.dev.yml exec db_associacoes \
  pg_isready -U kotaspay -d kotaspay_plataforma
docker compose --env-file .env.dev -f compose.dev.yml exec redis redis-cli ping
```

Os containers de desenvolvimento chamam-se
`kotaspay-dev-db_associacoes-1` e `kotaspay-dev-redis-1`. As portas publicadas
são somente `127.0.0.1:5434` e `127.0.0.1:6380`.

### 2. Preparar e executar o site institucional

Em outro terminal:

```bash
cd kotaspay_site
python -m venv .venv
source .venv/bin/activate
pip install -r requirements/desenvolvimento.txt
cp -n .env.example .env
```

No `.env`, gere uma `SECRET_KEY` própria e mantenha
`DATABASE_URL=sqlite:///db.sqlite3` e
`USAR_STORAGE_S3_OU_SEAWEEDFS=False`. Para integrar o link do site com a
plataforma local, use `URL_BASE_PLATAFORMA_ASSOCIACOES=http://localhost:8001/`.
`cp -n` preserva um `.env` existente; compare-o com `.env.example` e complete
manualmente as variáveis que estiverem faltando. Não use credenciais de exemplo
fora de uma máquina local.

Rode as migrações e inicie o servidor:

```bash
python manage.py check
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 8000
```

O site fica em `http://localhost:8000/` e o Admin do site institucional em
`http://localhost:8000/admin/`.

### 3. Preparar e executar a plataforma de Associações

Em outro terminal:

```bash
cd "site das associacoes e cooperativas"
python -m venv .venv
source .venv/bin/activate
pip install -r requirements/desenvolvimento.txt
cp -n .env.example .env
```

No `.env`, configure uma `SECRET_KEY` própria. Para o Compose de desenvolvimento
acima, use:

```env
DATABASE_URL=postgres://kotaspay:kotaspay_dev@localhost:5434/kotaspay_plataforma
CELERY_BROKER_URL=redis://localhost:6380/0
CELERY_TASK_ALWAYS_EAGER=True
USAR_STORAGE_S3_OU_SEAWEEDFS=False
```

Se o `.env` já existir, compare-o com `.env.example` e atualize-o manualmente;
`cp -n` não substitui arquivos existentes.

Prepare o banco e o tenant público:

```bash
python manage.py check
python manage.py makemigrations --check
python manage.py migrate_schemas --shared
python manage.py preparar_tenant_publico
```

Para criar o usuário do Admin, preencha `DJANGO_SUPERUSER_USERNAME`,
`DJANGO_SUPERUSER_EMAIL` e `DJANGO_SUPERUSER_PASSWORD` no `.env` e execute:

```bash
python manage.py criar_superusuario_do_env
```

Inicie o servidor:

```bash
python manage.py runserver 8001
```

O Admin fica em `http://localhost:8001/admin/`. Um tenant pode ser acessado por
`http://<tenant>.localhost:8001/` ou pelo caminho
`http://localhost:8001/org/<tenant>/`.

### 4. Encerrar o ambiente de desenvolvimento

Encerre os dois servidores com `Ctrl+C`. Para parar somente PostgreSQL e Redis:

```bash
cd infra_compartilhada
docker compose --env-file .env.dev -f compose.dev.yml down
```

Esse comando preserva os dados. `down -v` remove volumes e deve ser usado
somente quando a exclusão dos bancos locais for intencional.

## Homologação

HML usa os dois projetos, PostgreSQL, Redis, SeaweedFS e Nginx em containers.
O acesso local usa `.localhost`, bind em `127.0.0.1` e certificado de teste. No
servidor, usa os domínios `.com`/`.com.br`, certificados válidos e portas
`8080/8443`.

### HML local

Entre na pasta da infraestrutura:

```bash
cd infra_compartilhada
cp -n .env.hml.local.example .env.hml
```

Gere um certificado autoassinado para teste local. Não o use em servidores:

```bash
mkdir -p certs
openssl req -x509 -nodes -days 30 -newkey rsa:2048 \
  -keyout certs/privkey.pem -out certs/fullchain.pem \
  -subj '/CN=kotaspay.localhost' \
  -addext 'subjectAltName=DNS:kotaspay.localhost,DNS:www.kotaspay.localhost,DNS:app.kotaspay.localhost,DNS:*.app.kotaspay.localhost,DNS:kotaspay.com.br,DNS:www.kotaspay.com.br,DNS:app.kotaspay.com.br,DNS:*.app.kotaspay.com.br'
```

Valide e inicie os serviços:

```bash
docker compose --env-file .env.hml -f compose.yml config --quiet
docker compose --env-file .env.hml -f compose.yml up --build -d
docker compose --env-file .env.hml -f compose.yml ps
docker compose --env-file .env.hml -f compose.yml exec nginx nginx -t
```

Na primeira inicialização, o Compose cria as databases e papéis do PostgreSQL,
os buckets do SeaweedFS e executa as migrações de HML. Acompanhe os logs se
algum serviço não ficar ativo:

```bash
docker compose --env-file .env.hml -f compose.yml logs --tail=100 db seaweedfs institucional associacoes nginx
```

Abra no navegador:

- Institucional: `https://kotaspay.localhost:8443/hml/`
- Admin da plataforma: `https://kotaspay.localhost:8443/app/hml/`
- Saúde da plataforma: `https://kotaspay.localhost:8443/app/hml/saude/`
- Tenant por subdomínio: `https://<tenant>.app.kotaspay.localhost:8443/`
- Tenant por caminho: `https://kotaspay.localhost:8443/app/hml/org/<tenant>/`

O aviso do certificado é esperado em HML local. O prefixo `/hml` pertence ao
Institucional; `/app/hml` pertence à plataforma. Cada projeto tem seu próprio
caminho de arquivos estáticos.

Para parar HML sem apagar os dados:

```bash
docker compose --env-file .env.hml -f compose.yml down
```

### HML no servidor

1. Se ainda não houver configuração, copie `.env.hml.example` para `.env.hml`
   com `cp -n .env.hml.example .env.hml`.
2. Troque as chaves e senhas de exemplo, configure e-mail se necessário e
   proteja o arquivo com `chmod 600 .env.hml`.
3. Instale certificados válidos em `certs/fullchain.pem` e
   `certs/privkey.pem`. Eles devem cobrir os domínios `.com` e `.com.br`,
   incluindo os wildcards de tenants.
4. Configure DNS para os domínios e wildcards previstos no arquivo de ambiente.
5. Libere somente as portas `8080` e `8443` no firewall e inicie com os mesmos
   comandos da seção HML local, substituindo `.env.hml.local.example` por
   `.env.hml.example`.

Não reutilize o `.env.hml.local.example` nem o certificado autoassinado no
servidor.

## Produção

Produção usa os domínios `.com` sem prefixo no site institucional e `/app` na
plataforma. O `.com.br` redireciona para `.com`. Use o arquivo
`.env.prod.example` apenas como modelo; não o suba com os valores de exemplo.

### 1. Configurar a infraestrutura

Na pasta `infra_compartilhada/`, crie o arquivo de ambiente:

```bash
cp -n .env.prod.example .env.prod
chmod 600 .env.prod
```

Configure segredos únicos para os dois `SECRET_KEY`s, as senhas do PostgreSQL,
as credenciais do SeaweedFS e, se habilitado, o SMTP. Atualize URLs e domínios
conforme o servidor. Instale certificados válidos como
`certs/fullchain.pem` e `certs/privkey.pem`, cobrindo também os domínios
secundários `.com.br` e `*.app.kotaspay.com.br`.

Configure DNS para `kotaspay.com`, `www.kotaspay.com`, `app.kotaspay.com`,
`*.app.kotaspay.com` e os nomes `.com.br` correspondentes. No firewall público,
libere somente `80/443`.

### 2. Iniciar banco, Redis e armazenamento

```bash
docker compose --env-file .env.prod -f compose.yml config --quiet
docker compose --env-file .env.prod -f compose.yml build
docker compose --env-file .env.prod -f compose.yml up -d db redis seaweedfs
docker compose --env-file .env.prod -f compose.yml ps
```

Em um volume PostgreSQL vazio, o script de inicialização cria duas databases:
uma para o Institucional e outra para Associações, além de papéis separados
para aplicação e migrações. O script roda somente na criação do volume; mudar
as variáveis do `.env.prod` depois não altera senhas ou databases já existentes.
Para um volume existente, faça backup e confira os papéis antes de continuar.

### 3. Migrar a plataforma e iniciar os sites

Siga também o [runbook de migrações da plataforma](site%20das%20associacoes%20e%20cooperativas/docs/RUNBOOK_DE_MIGRACOES.md).
Antes do deploy, confirme o backup, valide as migrações e ensaie o procedimento
em HML. Com o banco pronto, execute as migrações da plataforma pelo papel
próprio:

```bash
docker compose --env-file .env.prod -f compose.yml run --rm \
  --entrypoint sh associacoes -c \
  'DATABASE_URL="$DATABASE_URL_MIGRACOES" python manage.py migrar_schemas_em_ondas &&
   DATABASE_URL="$DATABASE_URL_MIGRACOES" python manage.py preparar_tenant_publico'
```

Depois suba as aplicações, workers e Nginx:

```bash
docker compose --env-file .env.prod -f compose.yml up -d
docker compose --env-file .env.prod -f compose.yml exec nginx nginx -t
docker compose --env-file .env.prod -f compose.yml ps
```

Em produção, `EXECUTAR_MIGRACOES_NO_START=False` impede que o container de
Associações migre schemas ao iniciar. O Institucional executa `migrate` ao
iniciar seu container; verifique os logs após a atualização.

### 4. Verificar a publicação

- Institucional: `https://kotaspay.com/`
- Admin da plataforma: `https://kotaspay.com/app/admin/`
- Saúde da plataforma: `https://kotaspay.com/app/saude/`
- Tenant por subdomínio: `https://<tenant>.app.kotaspay.com/`
- Tenant por caminho: `https://kotaspay.com/app/org/<tenant>/`

Confira também os logs e o carregamento de CSS, JavaScript, imagens e arquivos:

```bash
docker compose --env-file .env.prod -f compose.yml logs --tail=100 nginx institucional associacoes
```

Os arquivos públicos passam pelo Nginx em `/files/...`. O navegador não acessa
diretamente o SeaweedFS, PostgreSQL ou Redis.

Para interromper produção preservando os volumes:

```bash
docker compose --env-file .env.prod -f compose.yml down
```

Não use `down -v` em produção: ele apaga os volumes nomeados, incluindo os dados
do banco e os uploads.

## Testes rápidos de conectividade

Em HML local, `curl --resolve` permite testar o Host e o TLS sem alterar o DNS
da máquina:

```bash
curl -kI --resolve kotaspay.localhost:8443:127.0.0.1 \
  https://kotaspay.localhost:8443/hml/
curl -kI --resolve kotaspay.localhost:8443:127.0.0.1 \
  https://kotaspay.localhost:8443/app/hml/admin/login/
curl -k --resolve kotaspay.localhost:8443:127.0.0.1 \
  https://kotaspay.localhost:8443/app/hml/saude/
```

No navegador, confira que CSS, JavaScript, imagens e fontes carregam sem 404 ou
500. Para testar um arquivo estático ou upload já existente, copie a URL exibida
pela página e consulte-a pelo domínio do Nginx:

```bash
curl -kI 'https://kotaspay.localhost:8443/hml/static/NOME_DO_ARQUIVO'
curl -kI 'https://kotaspay.localhost:8443/hml/files/institucional/CAMINHO_DO_OBJETO'
curl -kI 'https://kotaspay.localhost:8443/app/hml/files/associacoes/CAMINHO_DO_OBJETO'
```

Use objetos que existam no bucket: `GET` e `HEAD` devem funcionar. Listagem de
bucket, URLs com query string e métodos de escrita não devem ser aceitos pelo
Nginx. Em produção, use os mesmos caminhos sem `/hml` e sem a porta `8443`.

Confira os mapeamentos publicados:

```bash
docker compose --env-file .env.hml -f compose.yml port nginx 80
docker compose --env-file .env.hml -f compose.yml port nginx 443
docker compose --env-file .env.hml -f compose.yml port db 5432
docker compose --env-file .env.hml -f compose.yml port redis 6379
docker compose --env-file .env.hml -f compose.yml port seaweedfs 8333
```

Somente as portas do Nginx devem retornar um endereço. Repita a verificação
com `.env.prod` em produção. Para testes externos, execute os comandos a partir
de outro computador e confirme que apenas as portas públicas do Nginx estão
acessíveis.

## Outros guias

- [Infraestrutura compartilhada](infra_compartilhada/README.md)
- [Site institucional](kotaspay_site/README.md)
- [Plataforma de Associações](site%20das%20associacoes%20e%20cooperativas/README.md)
