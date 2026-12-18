from django.db import models


class StatusDaMigracaoDoSchema(models.TextChoices):
    EM_DIA = "em_dia", "Em dia"
    PENDENTE = "pendente", "Migração pendente"
    FALHOU = "falhou", "Migração falhou"


class EstadoDeMigracaoDoSchema(models.Model):
    """
    Estado da migração de cada schema de tenant (um registro por organização).

    Alimentado por `migrar_schemas_em_ondas`. Se o estado não for `em_dia`, o
    middleware de disponibilidade coloca SÓ aquela organização em manutenção.
    """

    organizacao = models.OneToOneField(
        "organizacoes.Organizacao",
        on_delete=models.CASCADE,
        related_name="estado_de_migracao",
        verbose_name="organização",
    )
    status = models.CharField(
        "status", max_length=20, choices=StatusDaMigracaoDoSchema.choices,
        default=StatusDaMigracaoDoSchema.EM_DIA,
    )
    detalhe = models.TextField("detalhe", blank=True)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        verbose_name = "estado de migração do schema"
        verbose_name_plural = "estados de migração dos schemas"

    def __str__(self) -> str:
        return f"{self.organizacao} — {self.get_status_display()}"
