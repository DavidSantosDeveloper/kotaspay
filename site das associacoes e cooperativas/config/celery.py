"""Configuração do Celery (fila de tarefas assíncronas e agendamentos periódicos)."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.desenvolvimento")

app = Celery("kotaspay_plataforma")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks(related_name="tarefas")
