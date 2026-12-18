"""
Cria (de forma idempotente) o superusuário do backoffice a partir de variáveis de ambiente.

Lê DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL e DJANGO_SUPERUSER_PASSWORD, que o
`settings` já carrega do arquivo `.env` (django-environ). A senha nunca é impressa.
"""

import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.isolamento.contexto import no_schema_publico


class Command(BaseCommand):
    help = (
        "Cria o superusuário do backoffice a partir de DJANGO_SUPERUSER_USERNAME/EMAIL/PASSWORD "
        "(.env ou ambiente). Idempotente: se o usuário já existe, não altera nada."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--ignorar-se-ausente", action="store_true",
            help="Não falha se as variáveis não estiverem definidas (usado no entrypoint do Docker).",
        )
        parser.add_argument(
            "--atualizar-senha", action="store_true",
            help="Se o usuário já existir, redefine a senha para a do ambiente e garante is_staff/is_superuser.",
        )

    def handle(self, *args, **opcoes):
        nome = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        senha = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")

        if not nome or not senha:
            if opcoes["ignorar_se_ausente"]:
                self.stdout.write("DJANGO_SUPERUSER_USERNAME/PASSWORD não definidas — nada a fazer.")
                return
            raise CommandError(
                "Defina DJANGO_SUPERUSER_USERNAME e DJANGO_SUPERUSER_PASSWORD (no .env ou no ambiente)."
            )

        Usuario = get_user_model()

        # Em desenvolvimento aceita qualquer senha; fora dele aplica os validadores do projeto.
        if not settings.DEBUG:
            try:
                validate_password(senha, user=Usuario(username=nome, email=email))
            except ValidationError as erro:
                raise CommandError(f"Senha do superusuário recusada: {' '.join(erro.messages)}") from erro

        with no_schema_publico():
            usuario = Usuario.objects.filter(username=nome).first()
            if usuario is None:
                Usuario.objects.create_superuser(username=nome, email=email, password=senha)
                self.stdout.write(self.style.SUCCESS(f"Superusuário '{nome}' criado."))
            elif opcoes["atualizar_senha"]:
                usuario.set_password(senha)
                usuario.is_staff = True
                usuario.is_superuser = True
                usuario.save(update_fields=["password", "is_staff", "is_superuser"])
                self.stdout.write(self.style.SUCCESS(f"Superusuário '{nome}' atualizado."))
            else:
                aviso = "" if usuario.is_superuser else " (atenção: NÃO é superusuário)"
                self.stdout.write(f"O usuário '{nome}' já existe{aviso} — nada alterado.")
