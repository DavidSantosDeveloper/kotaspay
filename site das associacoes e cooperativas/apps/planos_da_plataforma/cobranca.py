"""
Como a KotasPay cobra das organizações. A ORIGEM da cobrança (manual, gateway ou
banco) ainda não foi decidida (decisão 2 pendente): por isso existe uma interface
pequena e uma única implementação simples hoje (cobrança manual).
"""

from abc import ABC, abstractmethod

from apps.planos_da_plataforma.models import AssinaturaDaOrganizacao, StatusDaAssinatura


class ProvedorDeCobrancaDaPlataforma(ABC):
    @abstractmethod
    def assinatura_esta_em_dia(self, assinatura: AssinaturaDaOrganizacao) -> bool:
        ...


class ProvedorDeCobrancaManual(ProvedorDeCobrancaDaPlataforma):
    """Cobrança acompanhada manualmente pela equipe: em dia = assinatura ativa."""

    def assinatura_esta_em_dia(self, assinatura: AssinaturaDaOrganizacao) -> bool:
        return assinatura.status == StatusDaAssinatura.ATIVA
