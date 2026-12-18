from django.utils import timezone
from django_tenants.utils import get_public_schema_name


def ambiente_atual(request):
    """Disponibiliza a organização do subdomínio e o estado de demonstração nos templates."""
    tenant = getattr(request, "tenant", None)
    if tenant is None or tenant.schema_name == get_public_schema_name():
        return {"organizacao_atual": None, "em_demonstracao": False, "dias_restantes_da_demonstracao": None}
    dias = None
    if tenant.demonstracao_expira_em:
        dias = max((tenant.demonstracao_expira_em - timezone.now()).days, 0)
    return {
        "organizacao_atual": tenant,
        "em_demonstracao": tenant.ambiente_atual_e_de_demonstracao,
        "dias_restantes_da_demonstracao": dias,
    }
