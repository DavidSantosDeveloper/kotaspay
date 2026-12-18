"""
Migra os schemas conforme o RUNBOOK (docs/RUNBOOK_DE_MIGRACOES.md):
  1) schema compartilhado; 2) tenants canário; 3) demais em ondas.
Falha em canário aborta o deploy; falha isolada coloca só aquele tenant em manutenção.
"""

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django_tenants.utils import get_public_schema_name, schema_exists

from apps.isolamento.contexto import no_schema_publico
from apps.isolamento.models import EstadoDeMigracaoDoSchema, StatusDaMigracaoDoSchema
from apps.organizacoes.models import Organizacao


class Command(BaseCommand):
    help = "Migra schemas em ondas (compartilhado, canários, demais), registrando o estado de cada um."

    def add_arguments(self, parser):
        parser.add_argument("--tamanho-da-onda", type=int, default=10)

    def handle(self, *args, **opcoes):
        self.stdout.write("1/3 Migrando o schema compartilhado...")
        call_command("migrate_schemas", shared=True, interactive=False, verbosity=1)

        with no_schema_publico():
            tenants = list(
                Organizacao.objects.exclude(schema_name=get_public_schema_name()).order_by("-eh_canario", "id")
            )
        tenants = [o for o in tenants if schema_exists(o.schema_name)]
        canarios = [o for o in tenants if o.eh_canario]
        demais = [o for o in tenants if not o.eh_canario]

        self.stdout.write(f"2/3 Migrando {len(canarios)} tenant(s) canário...")
        for organizacao in canarios:
            if not self._migrar(organizacao):
                raise CommandError(
                    f"Canário '{organizacao.schema_name}' falhou: deploy ABORTADO. Veja EstadoDeMigracaoDoSchema."
                )

        tamanho = opcoes["tamanho_da_onda"]
        self.stdout.write(f"3/3 Migrando {len(demais)} tenant(s) em ondas de {tamanho}...")
        falhas = 0
        for inicio in range(0, len(demais), tamanho):
            for organizacao in demais[inicio:inicio + tamanho]:
                if not self._migrar(organizacao):
                    falhas += 1
        if falhas:
            self.stderr.write(f"{falhas} tenant(s) ficaram em manutenção por falha de migração.")
            raise CommandError("Migração concluída com falhas isoladas.")
        self.stdout.write(self.style.SUCCESS("Migração concluída sem falhas."))

    def _migrar(self, organizacao) -> bool:
        try:
            call_command(
                "migrate_schemas", schema_name=organizacao.schema_name, interactive=False, verbosity=0
            )
        except Exception as erro:  # noqa: BLE001 - registramos e seguimos para os demais
            self._registrar(organizacao, StatusDaMigracaoDoSchema.FALHOU, repr(erro))
            return False
        self._registrar(organizacao, StatusDaMigracaoDoSchema.EM_DIA, "")
        return True

    def _registrar(self, organizacao, status, detalhe):
        with no_schema_publico():
            EstadoDeMigracaoDoSchema.objects.update_or_create(
                organizacao=organizacao, defaults={"status": status, "detalhe": detalhe[:2000]}
            )
