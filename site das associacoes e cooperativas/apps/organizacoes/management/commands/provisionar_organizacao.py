from django.core.management.base import BaseCommand, CommandError

from apps.organizacoes.servicos.cadastro import cadastrar_organizacao
from apps.organizacoes.servicos.provisionamento import ProvisionadorDeOrganizacao
from apps.organizacoes.tipos import TipoDeOrganizacao


class Command(BaseCommand):
    help = "Cadastra e provisiona uma organização, ou retoma o provisionamento de uma existente (--retomar ID)."

    def add_arguments(self, parser):
        parser.add_argument("--nome")
        parser.add_argument("--tipo", choices=[TipoDeOrganizacao.ASSOCIACAO, TipoDeOrganizacao.COOPERATIVA])
        parser.add_argument("--gestor-nome")
        parser.add_argument("--gestor-email")
        parser.add_argument("--retomar", type=int, help="ID de uma organização em falha de provisionamento.")

    def handle(self, *args, **opcoes):
        if opcoes["retomar"]:
            sucesso = ProvisionadorDeOrganizacao().provisionar(opcoes["retomar"])
        else:
            obrigatorios = ["nome", "tipo", "gestor_nome", "gestor_email"]
            if not all(opcoes[campo] for campo in obrigatorios):
                raise CommandError("Informe --nome, --tipo, --gestor-nome e --gestor-email (ou --retomar ID).")
            organizacao = cadastrar_organizacao(
                nome=opcoes["nome"], tipo=opcoes["tipo"],
                nome_do_gestor=opcoes["gestor_nome"], email_do_gestor=opcoes["gestor_email"],
            )
            self.stdout.write(f"Organização {organizacao.pk} cadastrada (schema {organizacao.schema_name}).")
            sucesso = True  # com CELERY_TASK_ALWAYS_EAGER=False o worker conclui o provisionamento
        self.stdout.write(self.style.SUCCESS("OK") if sucesso else self.style.ERROR("Falhou: veja as etapas no admin."))
