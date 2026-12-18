from django.apps import AppConfig


class OrganizacoesConfig(AppConfig):
    """Organizações (tenants): cadastro, ciclo de vida, domínios e provisionamento."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.organizacoes"
    verbose_name = "Organizações"
