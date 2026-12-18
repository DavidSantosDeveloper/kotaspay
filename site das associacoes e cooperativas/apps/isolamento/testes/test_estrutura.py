from django.test import SimpleTestCase

from apps.isolamento.estrutura import schemas_divergentes


class SchemasDivergentesTest(SimpleTestCase):
    def test_sem_divergencia(self):
        base = frozenset({("coluna", "t", "c", "text", "NO")})
        self.assertEqual(schemas_divergentes({"a": base, "b": base, "c": base}), {})

    def test_aponta_o_schema_que_foge_da_maioria(self):
        base = frozenset({("coluna", "t", "c", "text", "NO")})
        diferente = base | {("trigger", "t", "x", "UPDATE", "BEFORE")}
        resultado = schemas_divergentes({"a": base, "b": base, "c": diferente})
        self.assertEqual(list(resultado), ["c"])

    def test_vazio(self):
        self.assertEqual(schemas_divergentes({}), {})
