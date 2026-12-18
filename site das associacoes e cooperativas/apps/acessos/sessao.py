"""Amarração da sessão ao tenant em que o login foi feito (defesa em profundidade)."""

CHAVE_DA_ORGANIZACAO_NA_SESSAO = "organizacao_vinculada_id"


def amarrar_sessao_ao_tenant(sessao, tenant) -> None:
    sessao[CHAVE_DA_ORGANIZACAO_NA_SESSAO] = tenant.pk


def sessao_pertence_ao_tenant(sessao, tenant) -> bool:
    return sessao.get(CHAVE_DA_ORGANIZACAO_NA_SESSAO) == tenant.pk
