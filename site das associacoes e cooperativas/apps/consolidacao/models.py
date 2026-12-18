from django.db import models


class ResumoFinanceiroDiario(models.Model):
    """
    Agregados diários por organização, para relatórios da PLATAFORMA (schema público).

    É DERIVADO e reconstruível a partir do ledger de cada tenant. Não contém dados
    pessoais (LGPD): só totais e contagens. Atualização esperada: consolidado em D-1.
    """

    organizacao = models.ForeignKey("organizacoes.Organizacao", on_delete=models.PROTECT, related_name="resumos")
    tipo_de_organizacao = models.CharField("tipo de organização", max_length=20, db_index=True)
    data = models.DateField("data", db_index=True)
    total_recebido = models.DecimalField("total recebido (líquido de estornos)", max_digits=14, decimal_places=2)
    total_em_aberto = models.DecimalField("total em aberto", max_digits=14, decimal_places=2)
    quantidade_de_associados_ativos = models.PositiveIntegerField("associados ativos")
    quantidade_de_associados_inadimplentes = models.PositiveIntegerField("associados inadimplentes")
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        verbose_name = "resumo financeiro diário"
        verbose_name_plural = "resumos financeiros diários"
        ordering = ["-data", "organizacao_id"]
        constraints = [
            models.UniqueConstraint(fields=["organizacao", "data"], name="resumo_unico_por_organizacao_e_dia")
        ]

    def __str__(self) -> str:
        return f"{self.organizacao} · {self.data}"


class StatusDaColeta(models.TextChoices):
    SUCESSO = "sucesso", "Sucesso"
    FALHA = "falha", "Falha"


class ColetaDoResumo(models.Model):
    """Registro de cada tentativa de coleta por organização (uma falha não para as demais)."""

    organizacao = models.ForeignKey("organizacoes.Organizacao", on_delete=models.PROTECT, related_name="coletas")
    data = models.DateField("data coletada")
    status = models.CharField("status", max_length=10, choices=StatusDaColeta.choices)
    erro = models.TextField("erro", blank=True)
    iniciada_em = models.DateTimeField("iniciada em")
    finalizada_em = models.DateTimeField("finalizada em")

    class Meta:
        verbose_name = "coleta de resumo"
        verbose_name_plural = "coletas de resumo"
        ordering = ["-iniciada_em"]
