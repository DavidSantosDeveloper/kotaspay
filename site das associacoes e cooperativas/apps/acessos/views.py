from django.contrib.auth.views import LoginView, LogoutView

from apps.acessos.forms import FormularioDeEntradaNaOrganizacao


class EntrarNaOrganizacaoView(LoginView):
    template_name = "acessos/entrar.html"
    authentication_form = FormularioDeEntradaNaOrganizacao
    redirect_authenticated_user = True


class SairDaOrganizacaoView(LogoutView):
    pass
