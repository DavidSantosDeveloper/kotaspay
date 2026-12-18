from datetime import date, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.consolidacao.servicos import divergencias_do_resumo


class Command(BaseCommand):
    help = "Compara os resumos consolidados com o ledger de cada tenant. Sai com erro se houver divergência."

    def add_arguments(self, parser):
        parser.add_argument("--data", help="AAAA-MM-DD (padrão: ontem)")

    def handle(self, *args, **opcoes):
        dia = date.fromisoformat(opcoes["data"]) if opcoes["data"] else timezone.localdate() - timedelta(days=1)
        divergencias = divergencias_do_resumo(dia)
        if divergencias:
            for item in divergencias:
                self.stderr.write(item)
            raise CommandError(f"{len(divergencias)} divergência(s) encontrada(s).")
        self.stdout.write(self.style.SUCCESS(f"Resumos de {dia} conferem com o ledger."))
