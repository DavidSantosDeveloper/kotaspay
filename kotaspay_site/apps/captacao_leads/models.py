from django.db import models


class TipoDeOrganizacao(models.TextChoices):
    ASSOCIACAO_DE_MORADORES = "associacao_de_moradores", "Associação de moradores"
    COOPERATIVA = "cooperativa", "Cooperativa"
    ASSOCIACAO_PROFISSIONAL = "associacao_profissional", "Associação profissional"
    OUTRA = "outra", "Outra"


class FaixaDeAssociados(models.TextChoices):
    ATE_50 = "ate_50", "Até 50"
    DE_51_A_100 = "de_51_a_100", "51–100"
    DE_101_A_150 = "de_101_a_150", "101–150"
    DE_151_A_200 = "de_151_a_200", "151–200"
    MAIS_DE_200 = "mais_de_200", "Mais de 200"


class ObjetivoDoContato(models.TextChoices):
    CONHECER_A_SOLUCAO = "conhecer_a_solucao", "Conhecer a solução"
    SOLICITAR_DEMONSTRACAO = "solicitar_demonstracao", "Solicitar demonstração"
    REDUZIR_INADIMPLENCIA = "reduzir_inadimplencia", "Reduzir inadimplência"
    MELHORAR_GESTAO_FINANCEIRA = "melhorar_gestao_financeira", "Melhorar gestão financeira"
    MELHORAR_TRANSPARENCIA = "melhorar_transparencia", "Melhorar transparência"
    OUTRO = "outro", "Outro"


class ContatoComercial(models.Model):
    """Registro de um contato comercial enviado pelo formulário do site institucional."""

    nome_completo = models.CharField("nome completo", max_length=200)
    email = models.EmailField("e-mail")
    whatsapp = models.CharField("WhatsApp", max_length=20)
    nome_da_organizacao = models.CharField("organização", max_length=200)
    tipo_de_organizacao = models.CharField(
        "tipo de organização", max_length=30, choices=TipoDeOrganizacao.choices
    )
    faixa_de_associados = models.CharField(
        "número aproximado de associados/cooperados",
        max_length=20,
        choices=FaixaDeAssociados.choices,
    )
    objetivo_do_contato = models.CharField(
        "objetivo do contato", max_length=30, choices=ObjetivoDoContato.choices
    )
    mensagem = models.TextField("mensagem", blank=True)
    aceitou_a_politica_em = models.DateTimeField(
        "aceitou a política de privacidade em", null=True, blank=True
    )
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "contato comercial"
        verbose_name_plural = "contatos comerciais"
        ordering = ["-criado_em"]

    def __str__(self) -> str:
        return f"{self.nome_completo} — {self.nome_da_organizacao}"


class PedidoDeSuporte(models.Model):
    """Registro de um pedido de suporte técnico enviado pelo usuário."""

    nome_completo = models.CharField("nome completo", max_length=200)
    email = models.EmailField("e-mail para retorno")
    assunto = models.CharField("assunto", max_length=200)
    mensagem = models.TextField("conteúdo da solicitação")
    aceitou_a_politica_em = models.DateTimeField(
        "aceitou a política de privacidade em", null=True, blank=True
    )
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "pedido de suporte"
        verbose_name_plural = "pedidos de suporte"
        ordering = ["-criado_em"]

    def __str__(self) -> str:
        return f"{self.assunto} — {self.nome_completo} ({self.email})"


class PedidoDeSuporteAnexo(models.Model):
    """Anexo enviado junto com a solicitação de suporte técnico."""

    pedido_de_suporte = models.ForeignKey(
        PedidoDeSuporte,
        on_delete=models.CASCADE,
        related_name="anexos",
        verbose_name="pedido de suporte",
    )
    arquivo = models.FileField("arquivo ou foto", upload_to="suporte/anexos/%Y/%m/%d/")
    criado_em = models.DateTimeField("enviado em", auto_now_add=True)

    class Meta:
        verbose_name = "anexo de suporte"
        verbose_name_plural = "anexos de suporte"
        ordering = ["criado_em"]

    def __str__(self) -> str:
        return f"Anexo de {self.pedido_de_suporte.assunto} ({self.arquivo.name})"
