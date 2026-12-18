from django.urls import path

from apps.captacao_leads.views import (
    FormularioDeContatoView,
    FormularioDePedidoDeSuporteView,
)

app_name = "captacao_leads"

urlpatterns = [
    path("", FormularioDeContatoView.as_view(), name="contato"),
    path("suporte/", FormularioDePedidoDeSuporteView.as_view(), name="pedido_suporte"),
]
