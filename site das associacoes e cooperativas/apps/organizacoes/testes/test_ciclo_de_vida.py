from django.test import SimpleTestCase

from apps.organizacoes.ciclo_de_vida import (
    STATUS_COM_ACESSO_AO_AMBIENTE,
    TRANSICOES_PERMITIDAS,
    TransicaoDeStatusInvalidaErro,
    validar_transicao,
)
from apps.organizacoes.tipos import StatusDaOrganizacao as S


class CicloDeVidaTest(SimpleTestCase):
    def test_todos_os_status_estao_na_tabela(self):
        self.assertEqual(set(TRANSICOES_PERMITIDAS), set(S))

    def test_caminho_feliz(self):
        for origem, destino in [
            (S.PROVISIONANDO, S.DEMONSTRACAO),
            (S.DEMONSTRACAO, S.ATIVANDO),
            (S.ATIVANDO, S.ATIVA),
            (S.ATIVA, S.SUSPENSA),
            (S.SUSPENSA, S.ATIVA),
            (S.ATIVA, S.ENCERRANDO),
            (S.ENCERRANDO, S.ENCERRADA),
        ]:
            validar_transicao(origem, destino)  # não levanta

    def test_nao_pula_etapas_importantes(self):
        for origem, destino in [
            (S.PROVISIONANDO, S.ATIVA),
            (S.DEMONSTRACAO, S.ATIVA),  # precisa passar por ATIVANDO
            (S.ATIVA, S.DEMONSTRACAO),
            (S.ENCERRADA, S.ATIVA),
            (S.ATIVA, S.ENCERRADA),
        ]:
            with self.assertRaises(TransicaoDeStatusInvalidaErro):
                validar_transicao(origem, destino)

    def test_encerrada_e_estado_final(self):
        self.assertEqual(TRANSICOES_PERMITIDAS[S.ENCERRADA], set())

    def test_somente_demonstracao_e_ativa_dao_acesso(self):
        self.assertEqual(STATUS_COM_ACESSO_AO_AMBIENTE, {S.DEMONSTRACAO, S.ATIVA})
