from django.http import HttpResponse
from django_tenants.utils import get_public_schema_name

from apps.isolamento.models import StatusDaMigracaoDoSchema

PAGINA_INDISPONIVEL = (
    "<!DOCTYPE html><html lang='pt-br'><meta charset='utf-8'><title>Ambiente indisponível</title>"
    "<body style='font-family:sans-serif;max-width:560px;margin:4rem auto;color:#0B1F33'>"
    "<h1>Ambiente indisponível no momento</h1><p>{mensagem}</p></body></html>"
)


class MiddlewareDeDisponibilidadeDaOrganizacao:
    """
    Bloqueia o acesso ao ambiente de uma organização quando ele não deve estar
    disponível: status sem acesso (provisionando, ativando, suspensa, expirada,
    encerrada...) ou migração de schema pendente/falha (manutenção só dela).
    O schema público (backoffice, webhooks) nunca é bloqueado aqui.
    """

    def __init__(self, obter_resposta):
        self.obter_resposta = obter_resposta

    def __call__(self, request):
        tenant = getattr(request, "tenant", None)
        if tenant is None or tenant.schema_name == get_public_schema_name():
            return self.obter_resposta(request)

        if not tenant.permite_acesso_ao_ambiente:
            return HttpResponse(
                PAGINA_INDISPONIVEL.format(mensagem="Este ambiente não está disponível. Fale com a KotasPay."),
                status=403,
            )

        estado = getattr(tenant, "estado_de_migracao", None)
        if estado is not None and estado.status != StatusDaMigracaoDoSchema.EM_DIA:
            return HttpResponse(
                PAGINA_INDISPONIVEL.format(mensagem="Estamos em manutenção. Volte em instantes."),
                status=503,
            )
        return self.obter_resposta(request)
