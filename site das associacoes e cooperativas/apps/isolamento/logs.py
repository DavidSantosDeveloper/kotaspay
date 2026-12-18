import logging

from django.db import connection


class FiltroDeLogComSchema(logging.Filter):
    """Acrescenta o schema ativo em todo registro de log (formato usa `{schema}`)."""

    def filter(self, record):
        record.schema = getattr(connection, "schema_name", "?")
        return True
