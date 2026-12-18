from django.db import models

from apps.associados.models import Associado


class TipoDeRegra(models.TextChoices):
    MENSALIDADE_FIXA = "mensalidade_fixa", "Mensalidade fixa"
    TAXA_EXTRAORDINARIA = "taxa_extraordinaria", "Taxa extraordinária"
    # Módulos de cooperativa: desligados até a validação com a gestão (decisão 12).
    COTA_PARTE = "cota_parte", "Integralização de cota-parte"
    RATEIO_DE_SOBRAS = "rateio_de_sobras", "Rateio de sobras"


class PlanoDeContribuicao(models.Model):
    """Plano definido PELA organização para seus associados (≠ plano da KotasPay)."""

    nome = models.CharField("nome", max_length=120)
    descricao = models.TextField("descrição", blank=True)
    tipo_de_regra = models.CharField("regra", max_length=30, choices=TipoDeRegra.choices)
    valor = models.DecimalField("valor", max_digits=12, decimal_places=2)
    dia_de_vencimento = models.PositiveSmallIntegerField("dia de vencimento", default=10)
    competencia_unica = models.DateField(
        "competência única", null=True, blank=True,
        help_text="Somente para taxa extraordinária: mês (dia 1) em que a cobrança é gerada.",
    )
    ativo = models.BooleanField("ativo", default=True)
    destaque = models.BooleanField(
        "plano em destaque",
        default=False,
        help_text='Exibe o badge "Mais popular" na página pública.',
    )

    class Meta:
        verbose_name = "plano de contribuição"
        verbose_name_plural = "planos de contribuição"
        ordering = ["nome"]
        constraints = [
            models.CheckConstraint(condition=models.Q(valor__gt=0), name="plano_valor_positivo"),
            models.CheckConstraint(
                condition=models.Q(dia_de_vencimento__gte=1, dia_de_vencimento__lte=31),
                name="plano_dia_de_vencimento_valido",
            ),
        ]

    def __str__(self) -> str:
        return self.nome


class StatusDaContribuicao(models.TextChoices):
    EM_ABERTO = "em_aberto", "Em aberto"
    PAGA = "paga", "Paga"
    CANCELADA = "cancelada", "Cancelada"


class Contribuicao(models.Model):
    """Cobrança de um associado em uma competência (mês) por um plano."""

    associado = models.ForeignKey(Associado, on_delete=models.PROTECT, related_name="contribuicoes")
    plano = models.ForeignKey(PlanoDeContribuicao, on_delete=models.PROTECT, related_name="contribuicoes")
    competencia = models.DateField("competência (dia 1 do mês)")
    valor = models.DecimalField("valor", max_digits=12, decimal_places=2)
    vencimento = models.DateField("vencimento")
    status = models.CharField(
        "status", max_length=20, choices=StatusDaContribuicao.choices, default=StatusDaContribuicao.EM_ABERTO
    )
    criada_em = models.DateTimeField("criada em", auto_now_add=True)

    class Meta:
        verbose_name = "contribuição"
        verbose_name_plural = "contribuições"
        ordering = ["-competencia", "associado_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["associado", "plano", "competencia"], name="contribuicao_unica_por_competencia"
            ),
            models.CheckConstraint(condition=models.Q(valor__gt=0), name="contribuicao_valor_positivo"),
        ]

    def __str__(self) -> str:
        return f"{self.associado} · {self.competencia:%m/%Y} · {self.valor}"
