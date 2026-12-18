from django.test import SimpleTestCase

from apps.organizacoes.nome_do_schema import (
    PADRAO_DO_NOME_DO_SCHEMA,
    SUBDOMINIOS_RESERVADOS,
    NomeInvalidoErro,
    gerar_nome_do_schema,
    gerar_subdominio,
    validar_nome_do_schema,
)


class NomeDoSchemaTest(SimpleTestCase):
    def test_formato_do_nome_gerado(self):
        nome = gerar_nome_do_schema("Associação dos Moradores do Bairro São José")
        self.assertRegex(nome, PADRAO_DO_NOME_DO_SCHEMA.pattern)
        self.assertLessEqual(len(nome), 63)
        self.assertTrue(nome.startswith("org_associacao_dos_moradores"))

    def test_nomes_iguais_geram_schemas_diferentes(self):
        self.assertNotEqual(gerar_nome_do_schema("Associação Centro"), gerar_nome_do_schema("Associação Centro"))

    def test_nome_so_com_simbolos_usa_valor_padrao(self):
        self.assertTrue(gerar_nome_do_schema("!!!").startswith("org_organizacao_"))

    def test_respeita_o_verificador_de_existencia(self):
        usados = []

        def ja_existe(candidato):
            usados.append(candidato)
            return len(usados) < 3  # as duas primeiras tentativas "colidem"

        gerar_nome_do_schema("Teste", ja_existe)
        self.assertEqual(len(usados), 3)

    def test_nome_invalido_e_recusado(self):
        for invalido in ["public", "org_", "ORG_x_abcdef", 'org_x"; DROP SCHEMA public;--_abcdef', "org_x_zzzzzz"]:
            with self.assertRaises(NomeInvalidoErro):
                validar_nome_do_schema(invalido)

    def test_nome_muito_longo_e_truncado(self):
        nome = gerar_nome_do_schema("a" * 500)
        self.assertLessEqual(len(nome), 63)


class SubdominioTest(SimpleTestCase):
    def test_subdominio_sem_acentos_e_em_minusculas(self):
        self.assertEqual(gerar_subdominio("Cooperativa São João"), "cooperativa-sao-joao")

    def test_subdominios_reservados_ganham_sufixo(self):
        for reservado in ["admin", "api", "www", "app"]:
            self.assertIn(reservado, SUBDOMINIOS_RESERVADOS)
            resultado = gerar_subdominio(reservado)
            self.assertNotEqual(resultado, reservado)
            self.assertTrue(resultado.startswith(f"{reservado}-"))

    def test_subdominio_existente_ganha_sufixo(self):
        resultado = gerar_subdominio("bairro", lambda candidato: candidato == "bairro")
        self.assertNotEqual(resultado, "bairro")
        self.assertTrue(resultado.startswith("bairro-"))
