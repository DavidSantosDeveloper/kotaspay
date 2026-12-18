"""
Roteamento dos TENANTS (cada associação/cooperativa, em seu próprio subdomínio).

Decisão de segurança: o Django Admin NÃO é exposto aqui. As tabelas do schema
`public` (organizações, usuários, vínculos) ficam visíveis pelo `search_path`
de qualquer requisição de tenant; expor um admin num subdomínio de tenant
poderia vazar dados de outras organizações. O backoffice da KotasPay vive
apenas em `config/urls_publico.py` (schema público).
"""

from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from apps.acessos.views import EntrarNaOrganizacaoView, SairDaOrganizacaoView

urlpatterns = [
    path("entrar/", EntrarNaOrganizacaoView.as_view(), name="entrar"),
    path("sair/", SairDaOrganizacaoView.as_view(), name="sair"),
    path("", include("apps.painel.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
