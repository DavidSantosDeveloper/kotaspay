from django.conf import settings
from django.db import connection
from django.test import Client, override_settings
from django_tenants.test.client import TenantClient
from django_tenants.utils import schema_context

from apps.acessos.models import PapelNaOrganizacao, VinculoComOrganizacao
from apps.associados.models import Associado
from apps.isolamento.testes.base import CasoDeTesteComDoisTenants
from apps.usuarios.models import Usuario

SENHA = "senha-forte-12345"


class IsolamentoDeDadosTest(CasoDeTesteComDoisTenants):
    def test_dados_de_um_tenant_nao_aparecem_no_outro(self):
        with schema_context(self.tenant.schema_name):
            Associado.objects.create(nome_completo="Só da A", documento="11111111111")
        with schema_context(self.tenant_b.schema_name):
            self.assertEqual(Associado.objects.count(), 0)
            # O mesmo documento é permitido em outro tenant: a unicidade vale POR organização.
            Associado.objects.create(nome_completo="Só da B", documento="11111111111")
        with schema_context(self.tenant.schema_name):
            self.assertEqual(Associado.objects.get().nome_completo, "Só da A")

    def test_cada_tenant_so_enxerga_as_proprias_tabelas_pelo_search_path(self):
        with schema_context(self.tenant_b.schema_name):
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_schema()")
                self.assertEqual(cursor.fetchone()[0], self.tenant_b.schema_name)


class IsolamentoDeAcessoTest(CasoDeTesteComDoisTenants):
    def _criar_usuario_com_vinculo(self, username, organizacao):
        usuario = Usuario.objects.create_user(username, f"{username}@x.com", SENHA)
        VinculoComOrganizacao.objects.create(
            usuario=usuario, organizacao=organizacao, papel=PapelNaOrganizacao.GESTOR
        )
        return usuario

    def _entrar(self, cliente, username):
        # O login precisa passar pela view (e pelo TenantMainMiddleware) para amarrar a sessão ao tenant.
        return cliente.post("/entrar/", {"username": username, "password": SENHA})

    def test_login_de_usuario_sem_vinculo_e_recusado(self):
        Usuario.objects.create_user("sem_vinculo", "sv@x.com", SENHA)
        cliente = TenantClient(self.tenant)
        resposta = self._entrar(cliente, "sem_vinculo")
        self.assertEqual(resposta.status_code, 200)  # reapresenta o formulário com erro genérico
        self.assertNotIn("_auth_user_id", cliente.session)

    def test_usuario_com_vinculo_acessa_o_painel_do_proprio_tenant(self):
        self._criar_usuario_com_vinculo("gestor_a", self.tenant)
        cliente = TenantClient(self.tenant)
        self._entrar(cliente, "gestor_a")
        self.assertEqual(cliente.get("/").status_code, 200)

    def test_usuario_do_tenant_a_nao_entra_no_tenant_b(self):
        self._criar_usuario_com_vinculo("gestor_a2", self.tenant)
        cliente_b = TenantClient(self.tenant_b)
        self._entrar(cliente_b, "gestor_a2")
        self.assertNotIn("_auth_user_id", cliente_b.session)

    def test_sessao_de_um_tenant_nao_vale_em_outro_mesmo_com_o_cookie_copiado(self):
        self._criar_usuario_com_vinculo("gestor_a3", self.tenant)
        cliente_a = TenantClient(self.tenant)
        self._entrar(cliente_a, "gestor_a3")
        nome_do_cookie = settings.SESSION_COOKIE_NAME

        cliente_b = TenantClient(self.tenant_b)
        cliente_b.cookies[nome_do_cookie] = cliente_a.cookies[nome_do_cookie].value
        self.assertEqual(cliente_b.get("/").status_code, 403)

    def test_host_desconhecido_responde_404(self):
        with override_settings(ALLOWED_HOSTS=["*"]):
            resposta = Client().get("/", HTTP_HOST="nao-cadastrado.example.org")
        self.assertEqual(resposta.status_code, 404)

    def test_admin_nao_existe_nos_tenants(self):
        self.assertEqual(TenantClient(self.tenant).get("/admin/").status_code, 404)


class SearchPathNaoVazaEntreRequisicoesTest(CasoDeTesteComDoisTenants):
    def test_conexao_volta_ao_schema_publico_apos_cada_requisicao(self):
        clientes = [TenantClient(self.tenant), TenantClient(self.tenant_b)]
        for rodada in range(10):
            cliente = clientes[rodada % 2]
            resposta = cliente.get("/entrar/")
            self.assertEqual(resposta.status_code, 200)
            self.assertEqual(connection.schema_name, self.nome_do_schema_publico())

    def test_contexto_de_schema_restaura_o_anterior_mesmo_com_excecao(self):
        antes = connection.schema_name
        with self.assertRaises(RuntimeError):
            with schema_context(self.tenant_b.schema_name):
                raise RuntimeError("falha no meio do bloco")
        self.assertEqual(connection.schema_name, antes)
