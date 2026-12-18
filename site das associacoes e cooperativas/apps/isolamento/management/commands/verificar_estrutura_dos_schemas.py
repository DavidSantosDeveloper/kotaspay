from django.core.management.base import BaseCommand, CommandError
from django_tenants.utils import get_public_schema_name, schema_exists

from apps.isolamento.contexto import no_schema_publico
from apps.isolamento.estrutura import (
    assinatura_da_estrutura,
    schemas_divergentes,
    triggers_do_ledger_ausentes,
)
from apps.organizacoes.models import Organizacao


class Command(BaseCommand):
    help = (
        "Detecta divergência de estrutura entre schemas de tenant e ausência das "
        "proteções do ledger imutável. Sai com erro se encontrar qualquer problema."
    )

    def handle(self, *args, **opcoes):
        with no_schema_publico():
            nomes = [
                nome
                for nome in Organizacao.objects.exclude(schema_name=get_public_schema_name())
                .values_list("schema_name", flat=True)
                if schema_exists(nome)
            ]

        problemas = []
        assinaturas = {}
        for nome in nomes:
            assinaturas[nome] = assinatura_da_estrutura(nome)
            ausentes = triggers_do_ledger_ausentes(nome)
            if ausentes:
                problemas.append(f"[{nome}] triggers do ledger ausentes: {sorted(ausentes)}")

        for nome, diferenca in schemas_divergentes(assinaturas).items():
            problemas.append(f"[{nome}] estrutura diverge da maioria: {diferenca[:10]}")

        if problemas:
            for problema in problemas:
                self.stderr.write(problema)
            raise CommandError(f"{len(problemas)} problema(s) de estrutura encontrado(s).")
        self.stdout.write(self.style.SUCCESS(f"{len(nomes)} schema(s) verificado(s): sem divergências."))
