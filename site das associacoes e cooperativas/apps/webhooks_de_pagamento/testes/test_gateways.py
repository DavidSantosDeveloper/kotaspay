from django.test import SimpleTestCase

from apps.webhooks_de_pagamento.gateways import obter_gateway


class RegistroDeGatewaysTest(SimpleTestCase):
    def test_sem_gateway_registrado_nao_ha_integracao(self):
        # Enquanto o gateway não for definido, a rota de webhook responde 501.
        self.assertIsNone(obter_gateway("qualquer-um"))
