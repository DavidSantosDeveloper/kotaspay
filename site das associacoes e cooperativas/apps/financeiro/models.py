from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.associados.models import Associado
from apps.contribuicoes.models import Contribuicao
from apps.financeiro.excecoes import LancamentoImutavelErro
from apps.pagamentos.models import Transacao


class NaturezaDoLancamento(models.TextChoices):
    CREDITO = "credito", "Crédito (entrada)"
    DEBITO = "debito", "Débito (saída)"


class OrigemDoLancamento(models.TextChoices):
    PAGAMENTO_CONFIRMADO = "pagamento_confirmado", "Pagamento confirmado"
    ESTORNO = "estorno", "Estorno"
    LANCAMENTO_MANUAL = "lancamento_manual", "Lançamento manual autorizado"


class LancamentoQuerySet(models.QuerySet):
    """Bloqueia no ORM qualquer escrita em massa que altere ou apague lançamentos."""

    def update(self, **kwargs):
        raise LancamentoImutavelErro("Lançamentos não podem ser atualizados.")

    def delete(self):
        raise LancamentoImutavelErro("Lançamentos não podem ser apagados.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise LancamentoImutavelErro("Lançamentos não podem ser atualizados.")


class LancamentoFinanceiro(models.Model):
    """
    Linha do LEDGER (livro-razão) da organização: registro IMUTÁVEL de movimentação.

    - Só se INSERE. Correção = novo lançamento de ESTORNO que referencia o original.
    - O saldo NUNCA é um campo: é sempre calculado somando os lançamentos.
    - Camadas de proteção: modelo (este arquivo), triggers e permissões no banco
      (apps/protecao_do_ledger), admin sem edição e idempotência por referência externa.
    """

    natureza = models.CharField("natureza", max_length=10, choices=NaturezaDoLancamento.choices)
    origem = models.CharField("origem", max_length=30, choices=OrigemDoLancamento.choices)
    valor = models.DecimalField("valor", max_digits=14, decimal_places=2)
    competencia = models.DateField("competência", null=True, blank=True)
    descricao = models.CharField("descrição", max_length=255, blank=True)
    associado = models.ForeignKey(Associado, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    contribuicao = models.ForeignKey(Contribuicao, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    transacao = models.ForeignKey(Transacao, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    lancamento_estornado = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="estorno",
        help_text="Preenchido apenas em estornos; a unicidade impede estornar duas vezes.",
    )
    referencia_externa = models.CharField(
        "referência externa", max_length=80, blank=True,
        help_text="Chave de idempotência (ex.: referência da cobrança no gateway).",
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    ocorrido_em = models.DateTimeField("ocorrido em", default=timezone.now)
    registrado_em = models.DateTimeField("registrado em", auto_now_add=True)

    objects = LancamentoQuerySet.as_manager()

    class Meta:
        verbose_name = "lançamento financeiro"
        verbose_name_plural = "lançamentos financeiros"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(valor__gt=0), name="lancamento_valor_positivo"),
            models.UniqueConstraint(
                fields=["origem", "referencia_externa"],
                condition=~models.Q(referencia_externa=""),
                name="lancamento_referencia_unica_por_origem",
            ),
        ]
        indexes = [models.Index(fields=["ocorrido_em"], name="lancamento_ocorrido_em_idx")]

    def __str__(self) -> str:
        return f"#{self.pk} {self.natureza} {self.valor}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise LancamentoImutavelErro("Lançamentos não podem ser alterados; registre um estorno.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise LancamentoImutavelErro("Lançamentos não podem ser apagados; registre um estorno.")
