import logging

from django.contrib.auth import logout
from django.http import HttpResponseForbidden
from django_tenants.utils import get_public_schema_name

from apps.acessos.sessao import sessao_pertence_ao_tenant
from apps.acessos.vinculos import usuario_tem_vinculo_ativo

logger_de_seguranca = logging.getLogger("seguranca")


class MiddlewareDeVinculoComOrganizacao:
    """
    O subdomínio IDENTIFICA o tenant, mas não AUTORIZA ninguém. A cada requisição
    de usuário autenticado em um tenant:
      1) a sessão precisa ter nascido neste mesmo tenant;
      2) o usuário precisa ter vínculo ativo com esta organização.
    Divergência encerra a sessão, registra alerta de segurança e responde 403.
    """

    def __init__(self, obter_resposta):
        self.obter_resposta = obter_resposta

    def __call__(self, request):
        tenant = getattr(request, "tenant", None)
        usuario = getattr(request, "user", None)
        if tenant is None or usuario is None or not usuario.is_authenticated:
            return self.obter_resposta(request)

        if not sessao_pertence_ao_tenant(request.session, tenant):
            return self._negar(request, tenant, "sessao_de_outro_tenant")

        if tenant.schema_name != get_public_schema_name() and not usuario_tem_vinculo_ativo(usuario, tenant):
            return self._negar(request, tenant, "usuario_sem_vinculo")

        return self.obter_resposta(request)

    @staticmethod
    def _negar(request, tenant, motivo):
        logger_de_seguranca.warning(
            "ACESSO NEGADO motivo=%s usuario=%s tenant=%s host=%s",
            motivo, request.user.pk, tenant.schema_name, request.get_host(),
        )
        logout(request)
        return HttpResponseForbidden("Acesso negado.")
