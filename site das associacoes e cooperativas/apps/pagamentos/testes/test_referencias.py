from django.test import SimpleTestCase

from apps.pagamentos.referencias import (
    ReferenciaInvalidaErro,
    extrair_organizacao_id,
    gerar_referencia_da_cobranca,
)


class ReferenciaDaCobrancaTest(SimpleTestCase):
    def test_ida_e_volta(self):
        self.assertEqual(extrair_organizacao_id(gerar_referencia_da_cobranca(42)), 42)

    def test_referencias_sao_unicas(self):
        self.assertNotEqual(gerar_referencia_da_cobranca(1), gerar_referencia_da_cobranca(1))

    def test_formatos_invalidos(self):
        for invalida in ["", None, "abc", "1-xyz", "1-" + "g" * 32, "-" + "a" * 32, "1;DROP TABLE x-" + "a" * 32]:
            with self.assertRaises(ReferenciaInvalidaErro):
                extrair_organizacao_id(invalida)
