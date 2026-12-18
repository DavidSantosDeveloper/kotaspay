from django.conf import settings
from django.db import models


class PapelNaOrganizacao(models.TextChoices):
    GESTOR = "gestor", "Gestor"
    TESOUREIRO = "tesoureiro", "Tesoureiro"
    ASSOCIADO = "associado", "Associado / cooperado"


class VinculoComOrganizacao(models.Model):
    """Autoriza um usuário a acessar UMA organização, com um papel."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vinculos")
    organizacao = models.ForeignKey(
        "organizacoes.Organizacao", on_delete=models.PROTECT, related_name="vinculos"
    )
    papel = models.CharField("papel", max_length=20, choices=PapelNaOrganizacao.choices)
    ativo = models.BooleanField("ativo", default=True)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "vínculo com organização"
        verbose_name_plural = "vínculos com organizações"
        constraints = [
            models.UniqueConstraint(fields=["usuario", "organizacao"], name="vinculo_unico_por_organizacao")
        ]

    def __str__(self) -> str:
        return f"{self.usuario} → {self.organizacao} ({self.papel})"
