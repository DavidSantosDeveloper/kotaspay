class LancamentoImutavelErro(Exception):
    """Lançamentos do ledger nunca são alterados nem apagados; corrija com ESTORNO."""


class EstornoNaoPermitidoErro(Exception):
    pass
