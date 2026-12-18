from django.contrib.admin import AdminSite
from django.test import RequestFactory, SimpleTestCase

from apps.organizacoes.admin import OrganizacaoAdmin
from apps.organizacoes.models import Organizacao


class OrganizacaoAdminTest(SimpleTestCase):
    def test_formulario_de_cadastro_contem_apenas_campos_editaveis(self):
        admin_organizacao = OrganizacaoAdmin(Organizacao, AdminSite())
        request = RequestFactory().get("/admin/organizacoes/organizacao/add/")

        formulario = admin_organizacao.get_form(request)

        self.assertEqual(
            list(formulario.base_fields),
            ["nome", "tipo", "nome_do_gestor_inicial", "email_do_gestor_inicial"],
        )
