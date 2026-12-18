from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.template.loader import get_template
from django.test import SimpleTestCase, override_settings
from django.urls import resolve

from apps.contribuicoes.models import TipoDeRegra
from apps.painel.views import PaginaInicialDoPainelView, PaginaPublicaDaOrganizacaoView


class PaginaPublicaDaOrganizacaoTests(SimpleTestCase):
    def test_raiz_exibe_a_pagina_publica_e_painel_fica_em_rota_propria(self):
        self.assertIs(resolve("/", urlconf="config.urls").func.view_class, PaginaPublicaDaOrganizacaoView)
        self.assertIs(resolve("/painel/", urlconf="config.urls").func.view_class, PaginaInicialDoPainelView)

    def test_login_redireciona_para_o_painel(self):
        self.assertEqual(settings.LOGIN_REDIRECT_URL, "painel:inicio")

    def test_lista_somente_planos_ativos_de_mensalidade(self):
        view = PaginaPublicaDaOrganizacaoView()
        with (
            patch("apps.painel.views.PlanoDeContribuicao.objects.filter") as filtrar,
            patch("apps.painel.views.Associado.objects.filter") as filtrar_associados,
        ):
            qs_planos = MagicMock()
            qs_planos.count.return_value = 0
            filtrar.return_value.annotate.return_value = qs_planos
            filtrar_associados.return_value.count.return_value = 0
            contexto = view.get_context_data()

        filtrar.assert_called_once_with(ativo=True, tipo_de_regra=TipoDeRegra.MENSALIDADE_FIXA)
        self.assertEqual(contexto["planos"], qs_planos)

    @override_settings(
        STORAGES={"staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}
    )
    def test_template_publico_apresenta_a_organizacao_e_preserva_noindex_na_demo(self):
        html = get_template("painel/pagina_publica.html").render(
            {
                "organizacao_atual": SimpleNamespace(
                    nome="Associação Teste",
                    email_contato="",
                    email_de_interesse="",
                ),
                "em_demonstracao": True,
                "dias_restantes_da_demonstracao": 14,
                "planos": [],
                "rotulo_entidade": "Associação",
                "rotulo_artigo": "a",
                "rotulo_tipo_badge": "Portal do Associado",
                "rotulo_membro": "Associados",
                "rotulo_membro_singular": "Associado",
                "rotulo_contribuicao": "Contribuição",
                "rotulo_adesao": "Associar-se",
                "rotulo_verbo_aderir": "se associar",
                "rotulo_cta_primario": "Quero me associar",
            }
        )

        self.assertIn("Associação Teste", html)
        self.assertIn("<h1>Associação Teste</h1>", html)
        self.assertIn("noindex, nofollow", html)
        self.assertIn("Perguntas frequentes", html)
