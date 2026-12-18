"""
Dados FICTÍCIOS do ambiente de demonstração.

Regras: nenhum dado real (nomes/documentos inventados), nenhum e-mail ou
telefone (nenhuma notificação real é enviada a pessoas) e nenhuma cobrança.
Estes dados são descartados na ativação (ver ativacao.py).
"""

from datetime import date
from decimal import Decimal

from apps.isolamento.contexto import no_schema_da_organizacao

NOMES_FICTICIOS = [
    "Ana Exemplo", "Bruno Modelo", "Carla Demonstração", "Diego Teste", "Elisa Amostra",
    "Fábio Ilustrativo", "Gabriela Fictícia", "Hugo Simulado", "Iara Padrão", "João Demonstrativo",
]


def carregar_dados_de_demonstracao(organizacao) -> None:
    from apps.associados.models import Associado
    from apps.contribuicoes.models import Contribuicao, PlanoDeContribuicao, TipoDeRegra
    from apps.contribuicoes.servicos import gerar_contribuicoes_da_competencia
    from apps.pagamentos.models import MeioDePagamento
    from apps.pagamentos.servicos import confirmar_transacao, criar_transacao_para_contribuicao

    with no_schema_da_organizacao(organizacao):
        if Associado.objects.exists():
            return  # idempotente: já carregado

        PlanoDeContribuicao.objects.create(
            nome="Mensalidade (demonstração)",
            tipo_de_regra=TipoDeRegra.MENSALIDADE_FIXA,
            valor=Decimal("50.00"),
            dia_de_vencimento=10,
        )
        for numero, nome in enumerate(NOMES_FICTICIOS, start=1):
            Associado.objects.create(
                nome_completo=f"{nome} (demo)",
                documento=f"{numero:011d}",  # documento inválido de propósito: dado fictício
            )

        hoje = date.today()
        competencia = hoje.replace(day=1)
        gerar_contribuicoes_da_competencia(organizacao, competencia)

        # Alguns pagamentos confirmados para o painel de demonstração ter movimento.
        for contribuicao in Contribuicao.objects.order_by("id")[:4]:
            transacao = criar_transacao_para_contribuicao(organizacao, contribuicao, MeioDePagamento.PIX)
            confirmar_transacao(transacao.pk)
