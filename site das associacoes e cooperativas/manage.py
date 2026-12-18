#!/usr/bin/env python
"""Utilitário de linha de comando do Django para a Plataforma de Associações e Cooperativas da KotasPay."""

import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.desenvolvimento")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as excecao:
        raise ImportError(
            "Não foi possível importar o Django. Verifique se ele está instalado "
            "e se o ambiente virtual está ativado."
        ) from excecao
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
