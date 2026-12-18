"""Exporta/importa somente a CONFIGURAÇÃO (planos) — usada na ativação, nunca dados financeiros."""

from decimal import Decimal

from apps.contribuicoes.models import PlanoDeContribuicao

CAMPOS = ["nome", "descricao", "tipo_de_regra", "valor", "dia_de_vencimento", "competencia_unica", "ativo"]


def exportar_planos_de_contribuicao() -> list[dict]:
    exportados = []
    for plano in PlanoDeContribuicao.objects.order_by("id"):
        item = {campo: getattr(plano, campo) for campo in CAMPOS}
        item["valor"] = str(plano.valor)
        item["competencia_unica"] = plano.competencia_unica.isoformat() if plano.competencia_unica else None
        exportados.append(item)
    return exportados


def importar_planos_de_contribuicao(planos: list[dict]) -> None:
    from datetime import date

    for item in planos:
        dados = dict(item)
        dados["valor"] = Decimal(dados["valor"])
        if dados.get("competencia_unica"):
            dados["competencia_unica"] = date.fromisoformat(dados["competencia_unica"])
        PlanoDeContribuicao.objects.get_or_create(nome=dados["nome"], defaults=dados)
