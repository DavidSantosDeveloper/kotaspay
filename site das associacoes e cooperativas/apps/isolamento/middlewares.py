from django.conf import settings
from django.db import connection
from django.http import Http404, HttpResponseRedirect
from django.urls import set_script_prefix, set_urlconf
from django_tenants.middleware.main import TenantMainMiddleware

from apps.organizacoes.models import Organizacao
from apps.organizacoes.tipos import TipoDeOrganizacao


class MiddlewareDeRestauracaoDoSchemaPublico:
    """
    Garante que, ao FINAL de toda requisição (inclusive com exceção), a conexão
    volte ao schema `public` e o prefixo/urlconf sejam limpos.

    É o "segundo reset" do search_path: o primeiro é feito pelo
    MiddlewareHibridoDeTenant no início da requisição. Deve ser o PRIMEIRO
    middleware da lista, para envolver todos os demais.
    """

    def __init__(self, obter_resposta):
        self.obter_resposta = obter_resposta

    def __call__(self, request):
        try:
            return self.obter_resposta(request)
        finally:
            connection.set_schema_to_public()
            set_script_prefix("/")
            set_urlconf(None)


class MiddlewareHibridoDeTenant(TenantMainMiddleware):
    """
    Resolve o tenant por subdomínio (padrão django-tenants) OU por prefixo
    de caminho `/org/<subdominio>/...` no domínio público/base.

    Permite que a plataforma opere tanto com subdomínios wildcard
    (`<org>.app.kotaspay.com`) quanto em domínio único (ex: `.up.railway.app`).
    """

    PREFIXO_CAMINHO = "/org/"

    def process_request(self, request):
        connection.set_schema_to_public()
        caminho = request.path_info
        dominio_base = settings.DOMINIO_BASE_DA_PLATAFORMA.lower()
        host = request.get_host().partition(":")[0].lower()
        usa_subdominio_de_tenant = host.endswith(f".{dominio_base}")
        prefixo_deploy = (
            "" if usa_subdominio_de_tenant else settings.PLATFORM_SCRIPT_PREFIX
        )

        if caminho == "/org" or caminho.startswith(self.PREFIXO_CAMINHO):
            partes = caminho[len("/org"):].lstrip("/").split("/", 1)
            subdominio = partes[0].strip() if partes else ""
            if not subdominio:
                raise Http404("Organização não informada.")

            # Garante barra final na raiz da organização (`/org/lacos` -> `/org/lacos/`)
            if len(partes) == 1 and not caminho.endswith("/"):
                return HttpResponseRedirect(f"{prefixo_deploy}/org/{subdominio}/")

            tenant = (
                Organizacao.objects.filter(subdominio=subdominio)
                .exclude(tipo=TipoDeOrganizacao.PLATAFORMA)
                .first()
            )
            if tenant is None:
                raise Http404("Organização não encontrada.")

            request.tenant = tenant
            connection.set_tenant(request.tenant)
            request.urlconf = settings.ROOT_URLCONF
            set_urlconf(settings.ROOT_URLCONF)

            prefixo = f"{prefixo_deploy}/org/{subdominio}"
            set_script_prefix(prefixo)
            request.META["SCRIPT_NAME"] = prefixo
            resto = partes[1] if len(partes) > 1 else ""
            request.path_info = f"/{resto}"
            request.path = f"{prefixo}{request.path_info}"
            return None

        set_script_prefix(f"{prefixo_deploy}/" if prefixo_deploy else "/")
        request.META["SCRIPT_NAME"] = prefixo_deploy
        return super().process_request(request)
