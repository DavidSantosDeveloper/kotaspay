from datetime import date

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models


class Associado(models.Model):
    """
    Associado (associação) ou cooperado (cooperativa): o mesmo núcleo para os dois tipos.

    Vive no schema da organização: a unicidade do documento vale POR organização
    (cada schema é independente), nunca globalmente.
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
        help_text="Conta global do usuário, se o associado tiver acesso ao sistema.",
    )
    nome_completo = models.CharField("nome completo", max_length=200)
    documento = models.CharField(
        "CPF/CNPJ (somente números)", max_length=14,
        validators=[RegexValidator(r"^\d{11}$|^\d{14}$", "Informe 11 (CPF) ou 14 (CNPJ) dígitos.")],
    )
    email = models.EmailField("e-mail", blank=True)
    telefone = models.CharField("telefone", max_length=20, blank=True)
    ativo = models.BooleanField("ativo", default=True)
    data_de_ingresso = models.DateField("data de ingresso", default=date.today)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "associado"
        verbose_name_plural = "associados"
        ordering = ["nome_completo"]
        constraints = [
            models.UniqueConstraint(fields=["documento"], name="documento_unico_na_organizacao")
        ]

    def __str__(self) -> str:
        return self.nome_completo
