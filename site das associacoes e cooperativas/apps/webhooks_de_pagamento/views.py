import json
import logging

from django.db import transaction
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from apps.webhooks_de_pagamento.gateways import obter_gateway
from apps.webhooks_de_pagamento.models import EventoDePagamentoRecebido

logger = logging.getLogger("seguranca")


@method_decorator(csrf_exempt, name="dispatch")
class RecebedorDeWebhookDePagamentoView(View):
    """
    Fluxo seguro: validar assinatura → gravar o evento bruto (idempotente) → responder rápido →
    processar de forma assíncrona. Sem gateway registrado, responde 501.
    """

    http_method_names = ["post"]

    def post(self, request, gateway):
        integracao = obter_gateway(gateway)
        if integracao is None:
            return JsonResponse({"erro": "gateway_nao_configurado"}, status=501)

        corpo = request.body
        if not integracao.validador.assinatura_e_valida(corpo, request.headers):
            logger.warning("WEBHOOK com assinatura inválida gateway=%s", gateway)
            return JsonResponse({"erro": "assinatura_invalida"}, status=401)

        try:
            carga = json.loads(corpo)
            interpretado = integracao.interpretador.interpretar(carga)
        except (ValueError, KeyError):
            return JsonResponse({"erro": "evento_invalido"}, status=400)

        evento, criado = EventoDePagamentoRecebido.objects.get_or_create(
            gateway=gateway,
            identificador_do_evento=interpretado.identificador_do_evento,
            defaults={"carga": carga},
        )
        if criado:
            from apps.webhooks_de_pagamento.tarefas import processar_evento_de_pagamento

            transaction.on_commit(lambda: processar_evento_de_pagamento.delay(evento.pk))
        return JsonResponse({"recebido": True})
