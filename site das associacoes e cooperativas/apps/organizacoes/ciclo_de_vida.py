"""
Máquina de estados do ciclo de vida de uma organização.

Todas as transições permitidas ficam NESTA tabela, num único lugar. Qualquer
mudança de status passa por `validar_transicao` (ver servicos/status.py).
"""

from apps.organizacoes.tipos import StatusDaOrganizacao as S

TRANSICOES_PERMITIDAS = {
    S.PROVISIONANDO: {S.DEMONSTRACAO, S.FALHA_NO_PROVISIONAMENTO},
    S.FALHA_NO_PROVISIONAMENTO: {S.PROVISIONANDO, S.ATIVANDO, S.ENCERRADA},
    S.DEMONSTRACAO: {S.ATIVANDO, S.DEMONSTRACAO_EXPIRADA, S.ENCERRADA},
    S.DEMONSTRACAO_EXPIRADA: {S.DEMONSTRACAO, S.ATIVANDO, S.ENCERRADA},
    S.ATIVANDO: {S.ATIVA, S.FALHA_NO_PROVISIONAMENTO},
    S.ATIVA: {S.SUSPENSA, S.ENCERRANDO},
    S.SUSPENSA: {S.ATIVA, S.ENCERRANDO},
    S.ENCERRANDO: {S.ENCERRADA},
    S.ENCERRADA: set(),
}

# Somente nestes status o ambiente (subdomínio) da organização fica acessível.
STATUS_COM_ACESSO_AO_AMBIENTE = {S.DEMONSTRACAO, S.ATIVA}


class TransicaoDeStatusInvalidaErro(Exception):
    """Tentativa de mudar o status da organização por um caminho não permitido."""


def validar_transicao(status_atual: str, novo_status: str) -> None:
    permitidos = TRANSICOES_PERMITIDAS.get(S(status_atual), set())
    if S(novo_status) not in permitidos:
        raise TransicaoDeStatusInvalidaErro(
            f"Transição não permitida: '{status_atual}' → '{novo_status}'."
        )
