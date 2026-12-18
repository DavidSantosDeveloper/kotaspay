# Garante que o Celery seja carregado junto com o Django (padrão recomendado pela documentação do Celery).
from config.celery import app as celery_app

__all__ = ("celery_app",)
