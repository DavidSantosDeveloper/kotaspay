"""
System checks de segurança do multi-tenant. Rodam em `manage.py check` e, em
produção, em `manage.py check --deploy`.
"""

from django.conf import settings
from django.core.checks import Error, Tags, Warning, register
from django.db import connections


@register(Tags.security)
def verificar_configuracao_de_isolamento(app_configs, **kwargs):
    problemas = []

    motor = settings.DATABASES["default"]["ENGINE"]
    if motor != "django_tenants.postgresql_backend":
        problemas.append(Error(
            "O banco padrão deve usar 'django_tenants.postgresql_backend'.",
            id="isolamento.E001",
        ))

    if getattr(settings, "SESSION_COOKIE_DOMAIN", None):
        problemas.append(Error(
            "SESSION_COOKIE_DOMAIN deve ser None: a sessão não pode valer entre subdomínios de tenants.",
            id="isolamento.E002",
        ))

    if getattr(settings, "SHOW_PUBLIC_IF_NO_TENANT_FOUND", False):
        problemas.append(Error(
            "SHOW_PUBLIC_IF_NO_TENANT_FOUND deve ser False: host desconhecido precisa responder 404.",
            id="isolamento.E003",
        ))

    if "*" in settings.ALLOWED_HOSTS and not settings.DEBUG:
        problemas.append(Error(
            "ALLOWED_HOSTS não pode conter '*' fora do desenvolvimento.",
            id="isolamento.E004",
        ))

    if settings.USE_X_FORWARDED_HOST:
        problemas.append(Warning(
            "USE_X_FORWARDED_HOST está ligado: só mantenha assim atrás de proxy reverso confiável, "
            "pois o Host define o tenant.",
            id="isolamento.W001",
        ))

    return problemas


@register(Tags.database, deploy=True)
def verificar_papel_do_banco_da_aplicacao(app_configs, databases=None, **kwargs):
    """Em produção a aplicação não pode conectar como superusuário nem com BYPASSRLS."""
    problemas = []
    for alias in databases or []:
        with connections[alias].cursor() as cursor:
            cursor.execute(
                "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
            )
            linha = cursor.fetchone()
        if linha and (linha[0] or linha[1]):
            problemas.append(Warning(
                "A aplicação está conectando ao banco com um papel privilegiado (superusuário ou "
                "BYPASSRLS). Use o papel restrito 'kotaspay_aplicacao' (ver infraestrutura/banco/).",
                id="isolamento.W002",
            ))
    return problemas
