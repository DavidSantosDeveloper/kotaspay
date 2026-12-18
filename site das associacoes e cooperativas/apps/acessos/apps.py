from django.apps import AppConfig


class AcessosConfig(AppConfig):
    """Vínculo usuário × organização × papel e amarração da sessão ao tenant (schema público)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.acessos"
    verbose_name = "Acessos"

    def ready(self):
        from apps.acessos import sinais  # noqa: F401
