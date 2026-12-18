from django.apps import AppConfig


class ContribuicoesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.contribuicoes"
    verbose_name = "Contribuições"

    def ready(self):
        # Importar as regras as registra no registro de regras (ver regras/registro.py).
        from apps.contribuicoes import regras  # noqa: F401
