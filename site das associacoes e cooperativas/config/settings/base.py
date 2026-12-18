"""
Configurações comuns a todos os ambientes da Plataforma de Associações e
Cooperativas da KotasPay (Fase 2 — projeto Django SEPARADO do site institucional).

Decisões de arquitetura refletidas aqui (detalhes em docs/DECISOES_MULTITENANT.md):
  - Multi-tenant por SCHEMA (PostgreSQL) com `django-tenants`;
  - Usuários GLOBAIS (schema público) + vínculo usuário × organização × papel;
  - Tenant identificado por SUBDOMÍNIO, mas autorizado por vínculo + sessão;
  - Dois papéis de banco em produção (migrações x aplicação) — ver infraestrutura/banco/.
"""

from pathlib import Path

import environ
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(DEBUG=(bool, False))

_arquivo_env = BASE_DIR / ".env"
if _arquivo_env.exists():
    environ.Env.read_env(_arquivo_env)

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")

# Domínio base da plataforma. O schema público responde nele (ex: app.kotaspay.com)
# e cada tenant responde em <subdominio>.<domínio base>.
DOMINIO_BASE_DA_PLATAFORMA = env("DOMINIO_BASE_DA_PLATAFORMA")
DOMINIOS_PUBLICOS_ALTERNATIVOS = env.list("DOMINIOS_PUBLICOS_ALTERNATIVOS", default=[])

# Lista restrita: o ponto inicial aceita o domínio base e seus subdomínios, nunca "*".
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[f".{DOMINIO_BASE_DA_PLATAFORMA}"])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

# O Host da requisição define o tenant: só confiar em X-Forwarded-Host se houver
# proxy reverso confiável configurado (decisão consciente, desligado por padrão).
USE_X_FORWARDED_HOST = env.bool("USE_X_FORWARDED_HOST", default=False)

# ---------------------------------------------------------------------------
# Multi-tenant (django-tenants)
# ---------------------------------------------------------------------------
SHARED_APPS = [
    "django_tenants",  # deve ser o primeiro
    "easy_thumbnails",
    "image_cropping",
    "apps.usuarios",
    "apps.organizacoes",
    "apps.acessos",
    "apps.planos_da_plataforma",
    "apps.consolidacao",
    "apps.webhooks_de_pagamento",
    "apps.isolamento",
    "apps.visoes_sql",
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.admin",
    "django.contrib.staticfiles",
]

TENANT_APPS = [
    "django.contrib.contenttypes",
    "apps.associados",
    "apps.contribuicoes",
    "apps.pagamentos",
    "apps.financeiro",
    "apps.protecao_do_ledger",
    "apps.painel",
]

INSTALLED_APPS = list(SHARED_APPS) + [app for app in TENANT_APPS if app not in SHARED_APPS]

TENANT_MODEL = "organizacoes.Organizacao"
TENANT_DOMAIN_MODEL = "organizacoes.Dominio"
PUBLIC_SCHEMA_URLCONF = "config.urls_publico"
ROOT_URLCONF = "config.urls"
# Host desconhecido => 404. NÃO ligar SHOW_PUBLIC_IF_NO_TENANT_FOUND.

DATABASE_ROUTERS = ("django_tenants.routers.TenantSyncRouter",)

DATABASES = {"default": env.db("DATABASE_URL")}
DATABASES["default"]["ENGINE"] = "django_tenants.postgresql_backend"
# 0 = uma conexão por requisição (mais conservador quanto ao search_path).
# Só aumentar depois de validar na prova de conceito de escala.
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=0)

# ---------------------------------------------------------------------------
# Autenticação: usuário GLOBAL (schema público)
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "usuarios.Usuario"
LOGIN_URL = "entrar"
LOGIN_REDIRECT_URL = "painel:inicio"
LOGOUT_REDIRECT_URL = "entrar"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Cookie de sessão por HOST: nunca definir SESSION_COOKIE_DOMAIN (a sessão de um
# subdomínio não pode ser enviada a outro). Há um system check que garante isso.
SESSION_COOKIE_DOMAIN = None
SESSION_COOKIE_NAME = "kp_sessao"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_DOMAIN = None

MIDDLEWARE = [
    "apps.isolamento.middlewares.MiddlewareDeRestauracaoDoSchemaPublico",
    "apps.isolamento.middlewares.MiddlewareHibridoDeTenant",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.organizacoes.middlewares.MiddlewareDeDisponibilidadeDaOrganizacao",
    "apps.acessos.middlewares.MiddlewareDeVinculoComOrganizacao",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.painel.contexto.ambiente_atual",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ---------------------------------------------------------------------------
# Cache e arquivos: sempre isolados por tenant
# ---------------------------------------------------------------------------
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "KEY_FUNCTION": "django_tenants.cache.make_key",
        "REVERSE_KEY_FUNCTION": "django_tenants.cache.reverse_key",
    }
}

# ---------------------------------------------------------------------------
# Armazenamento de mídia: Local (dev) ou SeaweedFS/S3 (homologação e produção)
# ---------------------------------------------------------------------------
USAR_STORAGE_S3_OU_SEAWEEDFS = env.bool("USAR_STORAGE_S3_OU_SEAWEEDFS", default=False)

if USAR_STORAGE_S3_OU_SEAWEEDFS:
    AWS_ACCESS_KEY_ID = (
        env("SEAWEEDFS_ACCESS_KEY_ID", default="")
        or env("AWS_ACCESS_KEY_ID", default="")
        or "kotaspay"
    )
    AWS_SECRET_ACCESS_KEY = (
        env("SEAWEEDFS_SECRET_ACCESS_KEY", default="")
        or env("AWS_SECRET_ACCESS_KEY", default="")
        or "kotaspay"
    )
    AWS_STORAGE_BUCKET_NAME = env("SEAWEEDFS_BUCKET_NAME", default=env("AWS_STORAGE_BUCKET_NAME", default="kotaspay-associacoes"))
    AWS_S3_ENDPOINT_URL = env("SEAWEEDFS_ENDPOINT_URL", default=env("AWS_S3_ENDPOINT_URL", default="http://seaweedfs:8333"))
    AWS_S3_CUSTOM_DOMAIN = env("SEAWEEDFS_CUSTOM_DOMAIN", default=env("AWS_S3_CUSTOM_DOMAIN", default=None))
    AWS_S3_URL_PROTOCOL = env("SEAWEEDFS_URL_PROTOCOL", default="https:")
    AWS_DEFAULT_ACL = "public-read"
    AWS_QUERYSTRING_AUTH = False
    AWS_S3_FILE_OVERWRITE = False

    STORAGES = {
        "default": {"BACKEND": "storages.backends.s3boto3.S3Boto3Storage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
    THUMBNAIL_DEFAULT_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"
else:
    STORAGES = {
        "default": {"BACKEND": "django_tenants.files.storage.TenantFileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Fortaleza"
USE_I18N = True
USE_TZ = True

PLATFORM_SCRIPT_PREFIX = env("PLATFORM_SCRIPT_PREFIX", default="").rstrip("/")
STATIC_URL = env("STATIC_URL", default="static/")
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = env("MEDIA_URL", default="/media/")
MEDIA_ROOT = BASE_DIR / "uploads_arquivos"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# django-image-cropping
from easy_thumbnails.conf import Settings as thumbnail_settings
THUMBNAIL_PROCESSORS = (
    "image_cropping.thumbnail_processors.crop_corners",
) + thumbnail_settings.THUMBNAIL_PROCESSORS
IMAGE_CROPPING_BACKEND = "image_cropping.backends.easy_thumbs.EasyThumbnailsBackend"
IMAGE_CROPPING_BACKEND_PARAMS = {}

# ---------------------------------------------------------------------------
# Celery (provisionamento, consolidação de relatórios, verificações)
# ---------------------------------------------------------------------------
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="redis://redis:6379/0")
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=False)
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TIMEZONE = TIME_ZONE
# Provisionar/ativar cria schemas e roda migrações: só o worker da fila "provisionamento",
# conectado com o papel de migrações (DATABASE_URL_MIGRACOES), faz isso. Os demais usam o papel restrito.
CELERY_TASK_ROUTES = {
    "apps.organizacoes.tarefas.provisionar_organizacao": {"queue": "provisionamento"},
    "apps.organizacoes.tarefas.ativar_organizacao": {"queue": "provisionamento"},
}
CELERY_BEAT_SCHEDULE = {
    "expirar-demonstracoes-vencidas": {
        "task": "apps.organizacoes.tarefas.expirar_demonstracoes_vencidas",
        "schedule": crontab(minute=0, hour="*/1"),
    },
    "coletar-resumos-financeiros": {
        "task": "apps.consolidacao.tarefas.coletar_resumos_do_dia_anterior",
        "schedule": crontab(minute=30, hour=2),
    },
    "verificar-resumos-consolidados": {
        "task": "apps.consolidacao.tarefas.verificar_resumos_consolidados",
        "schedule": crontab(minute=30, hour=4),
    },
}

# ---------------------------------------------------------------------------
# Regras de negócio configuráveis
# ---------------------------------------------------------------------------
# PENDENTE de decisão da gestão: prazo de validade do ambiente de demonstração.
DIAS_DE_VALIDADE_DA_DEMONSTRACAO = env.int("DIAS_DE_VALIDADE_DA_DEMONSTRACAO", default=14)
URL_DO_SITE_INSTITUCIONAL = env("URL_DO_SITE_INSTITUCIONAL", default="https://kotaspay.com")

HABILITAR_ENVIO_EMAIL = env.bool("HABILITAR_ENVIO_EMAIL", default=False)
EMAIL_REMETENTE_PADRAO = env("EMAIL_REMETENTE_PADRAO", default="contato@kotaspay.com")

# ---------------------------------------------------------------------------
# Logs: todo registro carrega o schema ativo (facilita auditar vazamentos)
# ---------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"com_schema": {"()": "apps.isolamento.logs.FiltroDeLogComSchema"}},
    "formatters": {
        "padrao": {"format": "{asctime} {levelname} [{schema}] {name}: {message}", "style": "{"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["com_schema"],
            "formatter": "padrao",
        }
    },
    "root": {"handlers": ["console"], "level": env("NIVEL_DE_LOG", default="INFO")},
}
