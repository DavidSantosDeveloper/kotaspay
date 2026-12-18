"""
Contratos para integrar gateways de pagamento — GATEWAY AINDA A DEFINIR.

Duas interfaces pequenas e separadas (ISP): validar a assinatura do webhook e
interpretar o evento são responsabilidades diferentes. Cada gateway novo é uma
implementação registrada aqui, sem alterar a view nem o processamento (OCP).
Enquanto nenhum gateway estiver registrado, a rota de webhook responde 501.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Mapping, Optional

TIPO_PAGAMENTO_CONFIRMADO = "pagamento_confirmado"


@dataclass(frozen=True)
class EventoInterpretado:
    identificador_do_evento: str
    referencia_da_cobranca: str
    tipo: str


class ValidadorDeAssinaturaDeWebhook(ABC):
    @abstractmethod
    def assinatura_e_valida(self, corpo: bytes, cabecalhos: Mapping[str, str]) -> bool:
        ...


class InterpretadorDeEventoDePagamento(ABC):
    @abstractmethod
    def interpretar(self, carga: dict) -> EventoInterpretado:
        ...


@dataclass(frozen=True)
class IntegracaoComGateway:
    validador: ValidadorDeAssinaturaDeWebhook
    interpretador: InterpretadorDeEventoDePagamento


_GATEWAYS: dict[str, IntegracaoComGateway] = {}


def registrar_gateway(slug: str, integracao: IntegracaoComGateway) -> None:
    _GATEWAYS[slug] = integracao


def obter_gateway(slug: str) -> Optional[IntegracaoComGateway]:
    return _GATEWAYS.get(slug)
