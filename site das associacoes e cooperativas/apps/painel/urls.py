from django.urls import path

from apps.painel.views import (
    AssociadoCreateView,
    AssociadoDeleteView,
    AssociadoUpdateView,
    PaginaInicialDoPainelView,
    PaginaPublicaDaOrganizacaoView,
    PlanoCreateView,
    PlanoDeleteView,
    PlanoUpdateView,
)

app_name = "painel"

urlpatterns = [
    path("", PaginaPublicaDaOrganizacaoView.as_view(), name="pagina_publica"),
    path("painel/", PaginaInicialDoPainelView.as_view(), name="inicio"),
    path("painel/membros/novo/", AssociadoCreateView.as_view(), name="membro_criar"),
    path("painel/membros/<int:pk>/editar/", AssociadoUpdateView.as_view(), name="membro_editar"),
    path("painel/membros/<int:pk>/excluir/", AssociadoDeleteView.as_view(), name="membro_excluir"),
    path("painel/planos/novo/", PlanoCreateView.as_view(), name="plano_criar"),
    path("painel/planos/<int:pk>/editar/", PlanoUpdateView.as_view(), name="plano_editar"),
    path("painel/planos/<int:pk>/excluir/", PlanoDeleteView.as_view(), name="plano_excluir"),
]
