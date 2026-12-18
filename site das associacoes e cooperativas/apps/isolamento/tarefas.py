from celery import Task
from django.db import connection


class TarefaSempreNoSchemaPublico(Task):
    """
    Classe base das tarefas Celery.

    Toda tarefa começa e termina no schema `public`; o schema de um tenant só
    é usado dentro de `no_schema_da_organizacao(...)`, e o identificador do
    tenant vem SEMPRE do banco (nunca direto do payload).
    """

    def __call__(self, *args, **kwargs):
        connection.set_schema_to_public()
        try:
            return super().__call__(*args, **kwargs)
        finally:
            connection.set_schema_to_public()
