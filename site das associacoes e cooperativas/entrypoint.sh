#!/bin/sh
set -e

export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.homologacao}"

# Aguarda o PostgreSQL (django-tenants exige PostgreSQL; não há fallback para SQLite).
python - <<'PY'
import os
import socket
import time
from urllib.parse import urlparse

url = urlparse(os.environ["DATABASE_URL"])
host, port = url.hostname, url.port or 5432
for tentativa in range(30, 0, -1):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f"Banco disponível em {host}:{port}.")
            break
    except OSError:
        print(f"Aguardando banco em {host}:{port}... ({tentativa} tentativas restantes)")
        time.sleep(2)
else:
    raise SystemExit("Banco indisponível após múltiplas tentativas.")
PY

# Se um comando customizado for passado (ex: `celery ...` na Railway), apenas aguarda o banco e executa-o.
if [ "$#" -gt 0 ]; then
    exec "$@"
fi

# Migrações no start: OK em homologação. EM PRODUÇÃO use EXECUTAR_MIGRACOES_NO_START=False e siga
# docs/RUNBOOK_DE_MIGRACOES.md (backup, canário, ondas). Se DATABASE_URL_MIGRACOES existir, as
# migrações usam o papel de migrações; a aplicação continua com o papel restrito (DATABASE_URL).
if [ "${EXECUTAR_MIGRACOES_NO_START:-True}" = "True" ]; then
    DATABASE_URL="${DATABASE_URL_MIGRACOES:-$DATABASE_URL}" python manage.py migrar_schemas_em_ondas
    DATABASE_URL="${DATABASE_URL_MIGRACOES:-$DATABASE_URL}" python manage.py preparar_tenant_publico
fi

# Garante que o bucket exista no SeaweedFS/S3 quando habilitado (idempotente).
if [ "${USAR_STORAGE_S3_OU_SEAWEEDFS:-False}" = "True" ] || [ "${USAR_STORAGE_S3_OU_SEAWEEDFS:-False}" = "true" ]; then
    python - <<'PY'
import os
import boto3
from botocore.exceptions import ClientError

endpoint = os.environ.get("SEAWEEDFS_ENDPOINT_URL", "http://seaweedfs:8333")
bucket = os.environ.get("SEAWEEDFS_BUCKET_NAME", "kotaspay-associacoes")
s3 = boto3.client(
    "s3",
    endpoint_url=endpoint,
    aws_access_key_id=os.environ.get("SEAWEEDFS_ACCESS_KEY_ID", "") or "kotaspay",
    aws_secret_access_key=os.environ.get("SEAWEEDFS_SECRET_ACCESS_KEY", "") or "kotaspay",
)
try:
    s3.head_bucket(Bucket=bucket)
    print(f"Bucket '{bucket}' disponível em {endpoint}.")
except ClientError:
    s3.create_bucket(Bucket=bucket)
    print(f"Bucket '{bucket}' criado em {endpoint}.")
except Exception as erro:
    print(f"Aviso: não foi possível verificar/criar o bucket '{bucket}' em {endpoint}: {erro}")
PY
fi

python manage.py collectstatic --noinput

# Superusuário do backoffice a partir de DJANGO_SUPERUSER_* (idempotente; ignora se não definidas).
python manage.py criar_superusuario_do_env --ignorar-se-ausente

exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers 3 --timeout 120 --graceful-timeout 30
