from django.db import models

from apps.contribuicoes.models import Contribuicao


class MeioDePagamento(models.TextChoices):
    PIX = "pix", "Pix"
    BOLETO = "boleto", "Boleto"
    CARTAO = "cartao", "Cartão"


class StatusDaTransacao(models.TextChoices):
    PENDENTE = "pendente", "Pendente"
    CONFIRMADA = "confirmada", "Confirmada"
    FALHOU = "falhou", "Falhou"
    ESTORNADA = "estornada", "Estornada"


class Transacao(models.Model):
    """Tentativa de pagamento de uma contribuição (gateway ainda a definir)."""

    contribuicao = models.ForeignKey(Contribuicao, on_delete=models.PROTECT, related_name="transacoes")
    valor = models.DecimalField("valor", max_digits=12, decimal_places=2)
    meio = models.CharField("meio", max_length=10, choices=MeioDePagamento.choices)
    status = models.CharField(
        "status", max_length=12, choices=StatusDaTransacao.choices, default=StatusDaTransacao.PENDENTE
    )
    referencia_da_cobranca = models.CharField("referência da cobrança", max_length=80, unique=True)
    criada_em = models.DateTimeField("criada em", auto_now_add=True)
    confirmada_em = models.DateTimeField("confirmada em", null=True, blank=True)

    class Meta:
        verbose_name = "transação"
        verbose_name_plural = "transações"
        ordering = ["-criada_em"]
        constraints = [models.CheckConstraint(condition=models.Q(valor__gt=0), name="transacao_valor_positivo")]

    def __str__(self) -> str:
        return f"{self.referencia_da_cobranca} ({self.get_status_display()})"
