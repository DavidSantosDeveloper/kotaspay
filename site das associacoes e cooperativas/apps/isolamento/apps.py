from django.apps import AppConfig


class IsolamentoConfig(AppConfig):
    """Proteções contra vazamento entre tenants: search_path, logs, checks e verificações de schema."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.isolamento"
    verbose_name = "Isolamento entre tenants"

    def ready(self):
        from apps.isolamento import checks  # noqa: F401  (registra os system checks)
