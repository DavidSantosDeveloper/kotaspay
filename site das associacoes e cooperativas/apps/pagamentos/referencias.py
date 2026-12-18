"""
Referência da cobrança enviada ao gateway: "<id_da_organizacao>-<token>".

É assim que um webhook (que chega SEM subdomínio de tenant) é associado à
organização correta. O id da organização é apenas uma DICA: a organização é
sempre buscada e validada no banco antes de abrir o schema dela.
"""

import re
import secrets

PADRAO = re.compile(r"^(?P<organizacao_id>\d+)-(?P<token>[0-9a-f]{32})$")


class ReferenciaInvalidaErro(ValueError):
    pass


def gerar_referencia_da_cobranca(organizacao_id: int) -> str:
    return f"{organizacao_id}-{secrets.token_hex(16)}"


def extrair_organizacao_id(referencia: str) -> int:
    correspondencia = PADRAO.match(referencia or "")
    if not correspondencia:
        raise ReferenciaInvalidaErro("Referência de cobrança em formato inválido.")
    return int(correspondencia.group("organizacao_id"))
