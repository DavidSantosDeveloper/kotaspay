from apps.contribuicoes.regras.base import RegraDeContribuicao

_REGRAS: dict[str, type[RegraDeContribuicao]] = {}


class RegraDesconhecidaErro(Exception):
    pass


class ModuloDeCooperativaDesabilitadoErro(Exception):
    """A regra pertence ao módulo de cooperativa, desligado para esta organização."""


def registrar_regra(tipo_de_regra: str):
    def decorador(classe):
        _REGRAS[str(tipo_de_regra)] = classe
        return classe

    return decorador


def obter_regra(tipo_de_regra: str, organizacao) -> RegraDeContribuicao:
    classe = _REGRAS.get(str(tipo_de_regra))
    if classe is None:
        raise RegraDesconhecidaErro(f"Regra de contribuição desconhecida: {tipo_de_regra!r}")
    if classe.exige_modulo_de_cooperativa and not organizacao.usa_modulo_de_cooperativa:
        raise ModuloDeCooperativaDesabilitadoErro(
            f"A regra {tipo_de_regra!r} pertence ao módulo de cooperativa, desligado para esta organização."
        )
    return classe()
