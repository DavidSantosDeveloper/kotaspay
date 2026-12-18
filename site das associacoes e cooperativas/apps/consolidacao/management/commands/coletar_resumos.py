from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.consolidacao.servicos import coletar_resumos_de_todas_as_organizacoes


class Command(BaseCommand):
    help = "Coleta os resumos financeiros de todas as organizações ativas (padrão: ontem). Idempotente."

    def add_arguments(self, parser):
        parser.add_argument("--data", help="AAAA-MM-DD")

    def handle(self, *args, **opcoes):
        dia = date.fromisoformat(opcoes["data"]) if opcoes["data"] else timezone.localdate() - timedelta(days=1)
        coletar_resumos_de_todas_as_organizacoes(dia)
        self.stdout.write(self.style.SUCCESS(f"Resumos de {dia} coletados."))
