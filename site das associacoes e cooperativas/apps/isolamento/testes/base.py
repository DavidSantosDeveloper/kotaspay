from django.conf import settings
from django.db import connection
from django_tenants.test.cases import TenantTestCase
from django_tenants.utils import get_public_schema_name

from apps.organizacoes.models import Dominio, Organizacao
from apps.organizacoes.tipos import StatusDaOrganizacao, TipoDeOrganizacao


class CasoDeTesteComDoisTenants(TenantTestCase):
    """
    Dois tenants reais (schemas com todas as migrações aplicadas): `cls.tenant` (A) e `cls.tenant_b` (B).
    Exige PostgreSQL e as migrações geradas (`makemigrations`). Rode com --settings=config.settings.testes.
    """

    DOMINIO_DO_TENANT_B = "b.test.com"

    @classmethod
    def setup_tenant(cls, tenant):
        tenant.nome = "Organização A"
        tenant.tipo = TipoDeOrganizacao.ASSOCIACAO
        tenant.status = StatusDaOrganizacao.ATIVA
        tenant.auto_create_schema = True  # em produção o schema é criado pelo provisionamento

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        connection.set_schema_to_public()
        cls.tenant_b = Organizacao(
            schema_name="teste_b", nome="Organização B",
            tipo=TipoDeOrganizacao.COOPERATIVA, status=StatusDaOrganizacao.ATIVA,
        )
        cls.tenant_b.auto_create_schema = True
        cls.tenant_b.save(verbosity=0)
        cls.dominio_b = Dominio.objects.create(domain=cls.DOMINIO_DO_TENANT_B, tenant=cls.tenant_b, is_primary=True)
        settings.ALLOWED_HOSTS.append(cls.DOMINIO_DO_TENANT_B)
        connection.set_tenant(cls.tenant)

    @classmethod
    def tearDownClass(cls):
        connection.set_schema_to_public()
        settings.ALLOWED_HOSTS.remove(cls.DOMINIO_DO_TENANT_B)
        cls.tenant_b.auto_drop_schema = True
        cls.tenant_b.delete(force_drop=True)
        super().tearDownClass()

    @staticmethod
    def schema_ativo():
        return connection.schema_name

    @staticmethod
    def nome_do_schema_publico():
        return get_public_schema_name()
