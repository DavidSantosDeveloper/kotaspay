from django.conf import settings
from django.test import Client, TestCase, override_settings
from django_tenants.utils import get_public_schema_name

from apps.organizacoes.models import Dominio, Organizacao
from apps.organizacoes.servicos.cadastro import cadastrar_organizacao
from apps.organizacoes.servicos.provisionamento import ProvisionadorDeOrganizacao
from apps.organizacoes.tipos import TipoDeOrganizacao


class RoteamentoHibridoTenantTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.publico, _ = Organizacao.objects.get_or_create(
            schema_name=get_public_schema_name(),
            defaults={"nome": "KotasPay Plataforma", "tipo": TipoDeOrganizacao.PLATAFORMA},
        )
        Dominio.objects.get_or_create(
            domain=settings.DOMINIO_BASE_DA_PLATAFORMA,
            defaults={"tenant": cls.publico, "is_primary": True},
        )
        cls.org = cadastrar_organizacao(
            nome="Associação Caminho Teste",
            tipo=TipoDeOrganizacao.ASSOCIACAO,
            nome_do_gestor="Gestor",
            email_do_gestor="gestor.caminho@exemplo.com",
        )
        ProvisionadorDeOrganizacao().provisionar(cls.org.pk)

    def test_acesso_por_caminho_e_por_subdominio_funcionam_juntos(self):
        cliente = Client()
        host_base = settings.DOMINIO_BASE_DA_PLATAFORMA

        # Acesso pelo prefixo `/org/<subdominio>/` no domínio base
        resp_caminho = cliente.get(f"/org/{self.org.subdominio}/", HTTP_HOST=host_base)
        self.assertEqual(resp_caminho.status_code, 200)
        self.assertContains(resp_caminho, "Associação Caminho Teste")
        self.assertContains(
            resp_caminho,
            f'{settings.PLATFORM_SCRIPT_PREFIX}/org/{self.org.subdominio}/entrar/',
        )

        # Redirect automático sem barra final (`/org/<subdominio>` -> `/org/<subdominio>/`)
        resp_sem_barra = cliente.get(f"/org/{self.org.subdominio}", HTTP_HOST=host_base)
        self.assertEqual(resp_sem_barra.status_code, 302)
        self.assertEqual(
            resp_sem_barra["Location"],
            f"{settings.PLATFORM_SCRIPT_PREFIX}/org/{self.org.subdominio}/",
        )

        # Acesso tradicional por subdomínio continua funcionando
        resp_sub = cliente.get("/", HTTP_HOST=f"{self.org.subdominio}.{host_base}")
        self.assertEqual(resp_sub.status_code, 200)
        self.assertContains(resp_sub, "Associação Caminho Teste")

    def test_organizacao_inexistente_no_prefixo_retorna_404(self):
        cliente = Client()
        resp = cliente.get("/org/nao-existe-123/", HTTP_HOST=settings.DOMINIO_BASE_DA_PLATAFORMA)
        self.assertEqual(resp.status_code, 404)

    @override_settings(
        PLATFORM_SCRIPT_PREFIX="/app/hml",
        ALLOWED_HOSTS=["kotaspay.com"],
    )
    def test_dominio_institucional_alternativo_atende_rotas_da_plataforma(self):
        Dominio.objects.get_or_create(
            domain="kotaspay.com",
            defaults={"tenant": self.publico, "is_primary": False},
        )
        resposta = Client().get("/saude/", HTTP_HOST="kotaspay.com")
        self.assertEqual(resposta.status_code, 200)

    @override_settings(PLATFORM_SCRIPT_PREFIX="/app/hml")
    def test_prefixo_hml_e_subdominio_de_tenant_geram_links_corretos(self):
        cliente = Client()
        host_base = settings.DOMINIO_BASE_DA_PLATAFORMA

        resposta_caminho = cliente.get(
            f"/org/{self.org.subdominio}/",
            HTTP_HOST=host_base,
        )
        self.assertEqual(resposta_caminho.status_code, 200)
        self.assertContains(
            resposta_caminho,
            f"/app/hml/org/{self.org.subdominio}/entrar/",
        )

        resposta_subdominio = cliente.get(
            "/",
            HTTP_HOST=f"{self.org.subdominio}.{host_base}",
        )
        self.assertEqual(resposta_subdominio.status_code, 200)
        self.assertContains(resposta_subdominio, 'href="/entrar/"')
        self.assertNotContains(resposta_subdominio, "/app/hml/entrar/")
