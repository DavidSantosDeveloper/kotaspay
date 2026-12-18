from django.apps import AppConfig


class PlanosDaPlataformaConfig(AppConfig):
    """Planos que a KotasPay cobra das organizações (diferentes dos planos de contribuição dos associados)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.planos_da_plataforma"
    verbose_name = "Planos da plataforma"
