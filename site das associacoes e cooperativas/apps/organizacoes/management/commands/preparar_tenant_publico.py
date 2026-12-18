from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django_tenants.utils import get_public_schema_name

from apps.isolamento.contexto import no_schema_publico
from apps.organizacoes.models import Dominio, Organizacao
from apps.organizacoes.tipos import StatusDaOrganizacao, TipoDeOrganizacao


class Command(BaseCommand):
    help = "Cria (de forma idempotente) o registro do schema público e o domínio base da plataforma."

    def handle(self, *args, **opcoes):
        with no_schema_publico():
            publico, criado = Organizacao.objects.get_or_create(
                schema_name=get_public_schema_name(),
                defaults={
                    "nome": "KotasPay (plataforma)",
                    "tipo": TipoDeOrganizacao.PLATAFORMA,
                    "status": StatusDaOrganizacao.ATIVA,
                    "ambiente_atual_e_de_demonstracao": False,
                },
            )
            Dominio.objects.get_or_create(
                domain=settings.DOMINIO_BASE_DA_PLATAFORMA,
                defaults={"tenant": publico, "is_primary": True},
            )
            for dominio_alternativo in settings.DOMINIOS_PUBLICOS_ALTERNATIVOS:
                dominio, _ = Dominio.objects.get_or_create(
                    domain=dominio_alternativo,
                    defaults={"tenant": publico, "is_primary": False},
                )
                if dominio.tenant_id != publico.pk:
                    raise CommandError(
                        f"O domínio alternativo '{dominio_alternativo}' já pertence "
                        "a outra organização."
                    )
                if dominio.is_primary:
                    dominio.is_primary = False
                    dominio.save(update_fields=["is_primary"])
        self.stdout.write(self.style.SUCCESS("Tenant público pronto." if criado else "Tenant público já existia."))
