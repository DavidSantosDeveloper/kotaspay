"""
Roteamento do schema PÚBLICO (domínio base da plataforma, ex: app.kotaspay.com).

Aqui ficam: o backoffice interno da KotasPay (Django Admin), o recebimento
de webhooks de pagamento e o endpoint de saúde. Nada disso deve existir nos
subdomínios dos tenants.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import path
from django.views.generic import RedirectView

from apps.webhooks_de_pagamento.views import RecebedorDeWebhookDePagamentoView


def verificar_saude(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("", RedirectView.as_view(pattern_name="admin:index"), name="raiz"),
    path("admin/", admin.site.urls),
    path(
        "webhooks/pagamentos/<slug:gateway>/",
        RecebedorDeWebhookDePagamentoView.as_view(),
        name="webhook_de_pagamento",
    ),
    path("saude/", verificar_saude, name="saude"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
