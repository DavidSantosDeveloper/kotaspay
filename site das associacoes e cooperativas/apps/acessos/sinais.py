from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from apps.acessos.sessao import amarrar_sessao_ao_tenant


@receiver(user_logged_in)
def amarrar_sessao_no_login(sender, request, user, **kwargs):
    """Todo login (admin do backoffice ou tenant) grava em qual tenant a sessão nasceu."""
    tenant = getattr(request, "tenant", None)
    if tenant is not None:
        amarrar_sessao_ao_tenant(request.session, tenant)
