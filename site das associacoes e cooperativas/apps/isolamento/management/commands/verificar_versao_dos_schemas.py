from django.core.management.base import BaseCommand, CommandError
from django_tenants.utils import get_public_schema_name, schema_exists

from apps.isolamento.contexto import no_schema_publico
from apps.isolamento.estrutura import migracoes_pendentes_do_schema
from apps.organizacoes.models import Organizacao


class Command(BaseCommand):
    help = "Lista schemas de tenant com migrações pendentes (sai com erro se houver)."

    def handle(self, *args, **opcoes):
        with no_schema_publico():
            nomes = list(
                Organizacao.objects.exclude(schema_name=get_public_schema_name())
                .values_list("schema_name", flat=True)
            )
        pendentes = {}
        for nome in nomes:
            if schema_exists(nome):
                faltando = migracoes_pendentes_do_schema(nome)
                if faltando:
                    pendentes[nome] = faltando
        if pendentes:
            for nome, faltando in pendentes.items():
                self.stderr.write(f"[{nome}] pendentes: {faltando}")
            raise CommandError(f"{len(pendentes)} schema(s) com migração pendente.")
        self.stdout.write(self.style.SUCCESS("Todos os schemas estão na versão atual."))
