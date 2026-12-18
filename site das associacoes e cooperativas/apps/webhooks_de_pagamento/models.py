from django.db import models


class StatusDoEventoDePagamento(models.TextChoices):
    RECEBIDO = "recebido", "Recebido"
    PROCESSADO = "processado", "Processado"
    REJEITADO = "rejeitado", "Rejeitado"
    FALHOU = "falhou", "Falhou no processamento"


class EventoDePagamentoRecebido(models.Model):
    """
    Evento bruto enviado por um gateway (schema público). A carga original é gravada
    ao receber e NÃO é alterada; só o andamento do processamento muda.
    A unicidade (gateway, identificador do evento) garante idempotência contra reenvios.
    """

    gateway = models.SlugField("gateway", max_length=40)
    identificador_do_evento = models.CharField("identificador do evento", max_length=120)
    carga = models.JSONField("carga recebida")
    status = models.CharField(
        "status", max_length=12, choices=StatusDoEventoDePagamento.choices,
        default=StatusDoEventoDePagamento.RECEBIDO, db_index=True,
    )
    detalhe = models.TextField("detalhe do processamento", blank=True)
    recebido_em = models.DateTimeField("recebido em", auto_now_add=True)
    processado_em = models.DateTimeField("processado em", null=True, blank=True)

    class Meta:
        verbose_name = "evento de pagamento recebido"
        verbose_name_plural = "eventos de pagamento recebidos"
        ordering = ["-recebido_em"]
        constraints = [
            models.UniqueConstraint(
                fields=["gateway", "identificador_do_evento"], name="evento_unico_por_gateway"
            )
        ]

    def __str__(self) -> str:
        return f"{self.gateway}:{self.identificador_do_evento} ({self.status})"
