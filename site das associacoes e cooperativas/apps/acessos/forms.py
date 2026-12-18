from django import forms
from django.contrib.auth.forms import AuthenticationForm

from apps.acessos.vinculos import usuario_tem_vinculo_ativo


class FormularioDeEntradaNaOrganizacao(AuthenticationForm):
    """Só entra quem tem vínculo ativo com a organização do subdomínio."""

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not usuario_tem_vinculo_ativo(user, self.request.tenant):
            # Mensagem genérica de propósito: não revelar se a conta existe em outra organização.
            raise forms.ValidationError(
                "Não foi possível entrar com estas credenciais.", code="invalid_login"
            )
