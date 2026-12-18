import os
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from apps.usuarios.models import Usuario

SENHA_FORTE = "Senha-Forte-Do-Teste-9182!"
AMBIENTE = {
    "DJANGO_SUPERUSER_USERNAME": "admin_do_env",
    "DJANGO_SUPERUSER_EMAIL": "admin@exemplo.com",
    "DJANGO_SUPERUSER_PASSWORD": SENHA_FORTE,
}


class CriarSuperusuarioDoEnvTest(TestCase):
    def _executar(self, ambiente=None, **opcoes):
        saida = StringIO()
        with mock.patch.dict(os.environ, ambiente or {}, clear=False):
            if ambiente is None:
                for chave in AMBIENTE:
                    os.environ.pop(chave, None)
            call_command("criar_superusuario_do_env", stdout=saida, **opcoes)
        return saida.getvalue()

    def test_cria_o_superusuario_a_partir_do_ambiente(self):
        self._executar(AMBIENTE)
        usuario = Usuario.objects.get(username="admin_do_env")
        self.assertTrue(usuario.is_superuser and usuario.is_staff)
        self.assertEqual(usuario.email, "admin@exemplo.com")
        self.assertTrue(usuario.check_password(SENHA_FORTE))

    def test_e_idempotente_e_nao_altera_a_senha_existente(self):
        self._executar(AMBIENTE)
        saida = self._executar({**AMBIENTE, "DJANGO_SUPERUSER_PASSWORD": "Outra-Senha-Forte-5521!"})
        self.assertIn("já existe", saida)
        self.assertEqual(Usuario.objects.filter(username="admin_do_env").count(), 1)
        self.assertTrue(Usuario.objects.get(username="admin_do_env").check_password(SENHA_FORTE))

    def test_atualizar_senha_redefine_a_senha(self):
        self._executar(AMBIENTE)
        nova = "Outra-Senha-Forte-5521!"
        self._executar({**AMBIENTE, "DJANGO_SUPERUSER_PASSWORD": nova}, atualizar_senha=True)
        self.assertTrue(Usuario.objects.get(username="admin_do_env").check_password(nova))

    def test_sem_variaveis_falha_ou_ignora_conforme_a_opcao(self):
        with self.assertRaises(CommandError):
            self._executar(None)
        saida = self._executar(None, ignorar_se_ausente=True)
        self.assertIn("nada a fazer", saida)
        self.assertFalse(Usuario.objects.exists())

    @override_settings(DEBUG=False)
    def test_fora_do_desenvolvimento_senha_fraca_e_recusada(self):
        with self.assertRaises(CommandError):
            self._executar({**AMBIENTE, "DJANGO_SUPERUSER_PASSWORD": "admin123"})
        self.assertFalse(Usuario.objects.exists())

    @override_settings(DEBUG=True)
    def test_em_desenvolvimento_senha_simples_e_aceita(self):
        self._executar({**AMBIENTE, "DJANGO_SUPERUSER_PASSWORD": "admin123"})
        self.assertTrue(Usuario.objects.filter(username="admin_do_env").exists())
