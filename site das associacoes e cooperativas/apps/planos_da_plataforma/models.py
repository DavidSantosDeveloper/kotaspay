from django.db import models


class PlanoDaKotasPay(models.Model):
    """Plano global, definido pela KotasPay e válido para todas as organizações."""

    nome = models.CharField("nome", max_length=120)
    descricao = models.TextField("descrição", blank=True)
    valor_mensal = models.DecimalField("valor mensal", max_digits=10, decimal_places=2)
    limite_de_associados = models.PositiveIntegerField("limite de associados", null=True, blank=True)
    ativo = models.BooleanField("ativo", default=True)

    class Meta:
        verbose_name = "plano da KotasPay"
        verbose_name_plural = "planos da KotasPay"
        ordering = ["valor_mensal"]

    def __str__(self) -> str:
        return self.nome


class StatusDaAssinatura(models.TextChoices):
    EM_NEGOCIACAO = "em_negociacao", "Em negociação"
    ATIVA = "ativa", "Ativa"
    SUSPENSA = "suspensa", "Suspensa"
    ENCERRADA = "encerrada", "Encerrada"


class AssinaturaDaOrganizacao(models.Model):
    """O plano da KotasPay contratado por uma organização."""

    organizacao = models.ForeignKey(
        "organizacoes.Organizacao", on_delete=models.PROTECT, related_name="assinaturas"
    )
    plano = models.ForeignKey(PlanoDaKotasPay, on_delete=models.PROTECT, related_name="assinaturas")
    status = models.CharField(
        "status", max_length=20, choices=StatusDaAssinatura.choices, default=StatusDaAssinatura.EM_NEGOCIACAO
    )
    valor_acordado = models.DecimalField("valor acordado", max_digits=10, decimal_places=2, null=True, blank=True)
    inicio = models.DateField("início", null=True, blank=True)
    fim = models.DateField("fim", null=True, blank=True)
    criada_em = models.DateTimeField("criada em", auto_now_add=True)

    class Meta:
        verbose_name = "assinatura da organização"
        verbose_name_plural = "assinaturas das organizações"
        constraints = [
            models.UniqueConstraint(
                fields=["organizacao"],
                condition=models.Q(status="ativa"),
                name="uma_assinatura_ativa_por_organizacao",
            )
        ]

    def __str__(self) -> str:
        return f"{self.organizacao} — {self.plano} ({self.get_status_display()})"
