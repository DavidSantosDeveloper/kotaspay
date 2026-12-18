from django.conf import settings
from django.core.files.storage import FileSystemStorage, default_storage
from django.db import models
from django.utils import timezone
from django_tenants.models import DomainMixin, TenantMixin
from image_cropping import ImageRatioField

from apps.organizacoes.ciclo_de_vida import STATUS_COM_ACESSO_AO_AMBIENTE
from apps.organizacoes.tipos import StatusDaOrganizacao, TipoDeOrganizacao


def logo_storage():
    """
    Armazenamento específico para logos das organizações (sempre no prefixo `public/`).
    Em dev local grava em `MEDIA_ROOT/public`; em homologação/produção com
    SeaweedFS/S3 grava no bucket compartilhado com prefixo `public/`.
    """
    if getattr(settings, "USAR_STORAGE_S3_OU_SEAWEEDFS", False):
        from storages.backends.s3boto3 import S3Boto3Storage

        return S3Boto3Storage(location="public")
    return FileSystemStorage(
        location=settings.MEDIA_ROOT / "public",
        base_url=f"{settings.MEDIA_URL}public/",
    )


class SchemaImutavelErro(Exception):
    """O nome do schema de uma organização não pode ser alterado depois de criado."""


class ExclusaoDeOrganizacaoProibidaErro(Exception):
    """Organizações nunca são apagadas (há dados financeiros); use o ciclo de vida."""


class Organizacao(TenantMixin):
    """
    Tenant da plataforma: uma associação ou uma cooperativa (um schema por organização).

    `auto_create_schema = False` de propósito: o schema é criado pelo
    provisionamento, em etapas rastreáveis (ver servicos/provisionamento.py),
    e não de forma implícita ao salvar.
    """

    auto_create_schema = False
    auto_drop_schema = False

    nome = models.CharField("nome", max_length=200)
    subdominio = models.SlugField("subdomínio", max_length=63, unique=True, null=True, blank=True)
    tipo = models.CharField("tipo", max_length=20, choices=TipoDeOrganizacao.choices)
    status = models.CharField(
        "status", max_length=30, choices=StatusDaOrganizacao.choices,
        default=StatusDaOrganizacao.PROVISIONANDO, db_index=True,
    )
    status_atualizado_em = models.DateTimeField("status atualizado em", default=timezone.now)

    nome_do_gestor_inicial = models.CharField("nome do gestor inicial", max_length=200, blank=True)
    email_do_gestor_inicial = models.EmailField("e-mail do gestor inicial", blank=True)

    # Toda organização nasce em demonstração (dados fictícios, sem cobrança).
    ambiente_atual_e_de_demonstracao = models.BooleanField("ambiente atual é de demonstração", default=True)
    demonstracao_expira_em = models.DateTimeField("demonstração expira em", null=True, blank=True)
    contrato_confirmado_em = models.DateTimeField("contrato confirmado em", null=True, blank=True)

    eh_canario = models.BooleanField(
        "tenant canário", default=False,
        help_text="Migrado primeiro em cada deploy; se falhar, o deploy é abortado.",
    )
    # Módulos de cooperativa ficam DESLIGADOS até a validação com a gestão (decisão 12).
    usa_modulo_de_cooperativa = models.BooleanField("usa módulo de cooperativa", default=False)

    # Identidade visual (White-label)
    logo = models.ImageField(
        "logo",
        upload_to="logos_organizacoes/",
        null=True,
        blank=True,
        storage=logo_storage,
        help_text="Após escolher o arquivo, clique em 'Salvar e continuar editando' para exibir a caixa de recorte abaixo.",
    )
    cropping = ImageRatioField(
        "logo",
        "400x160",
        free_crop=True,
        help_text="Selecione a área da logo para exibição no site (aparece após salvar a imagem).",
    )
    cor_primaria = models.CharField("cor primária", max_length=7, default="#000000", help_text="Hexadecimal (ex: #FF5733)")
    cor_fundo_hero = models.CharField("cor de fundo do hero", max_length=7, default="#F8F9FA", help_text="Hexadecimal (ex: #F8F9FA)")

    # Dados legais (exibidos no rodapé e checkout)
    razao_social = models.CharField("razão social", max_length=255, blank=True)
    cnpj = models.CharField("CNPJ", max_length=20, blank=True)
    endereco = models.TextField("endereço", blank=True)
    email_contato = models.EmailField("e-mail de contato", blank=True)

    # Conteúdo institucional da página pública (opcional — tem fallback genérico)
    descricao_curta = models.TextField(
        "descrição curta (hero)",
        blank=True,
        help_text="Subtítulo exibido no topo da página pública da organização.",
    )
    missao = models.TextField(
        "missão",
        blank=True,
        help_text="Propósito e razão de existir da organização (exibido em 'Quem somos').",
    )
    visao = models.TextField(
        "visão",
        blank=True,
        help_text="Onde a organização quer chegar e o futuro que busca construir.",
    )
    email_de_interesse = models.EmailField(
        "e-mail para novos interessados",
        blank=True,
        help_text="Destino do botão 'Tenho interesse' nos planos. Se vazio, usa o e-mail de contato.",
    )

    criada_em = models.DateTimeField("criada em", auto_now_add=True)

    class Meta:
        verbose_name = "organização"
        verbose_name_plural = "organizações"
        ordering = ["nome"]

    def __str__(self) -> str:
        return self.nome

    @property
    def permite_acesso_ao_ambiente(self) -> bool:
        return self.status in STATUS_COM_ACESSO_AO_AMBIENTE

    def save(self, *args, **kwargs):
        if self.pk is not None:
            schema_gravado = (
                type(self).objects.filter(pk=self.pk).values_list("schema_name", flat=True).first()
            )
            if schema_gravado is not None and schema_gravado != self.schema_name:
                raise SchemaImutavelErro(
                    f"O schema da organização {self.pk} é imutável ({schema_gravado!r})."
                )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Só a suíte de testes (config.settings.testes) pode apagar tenants, para o teardown
        # do django-tenants. Em qualquer outro ambiente a exclusão é proibida (dados financeiros).
        if not getattr(settings, "PERMITIR_EXCLUSAO_DE_ORGANIZACAO", False):
            raise ExclusaoDeOrganizacaoProibidaErro(
                "Organizações não são apagadas. Use o ciclo de vida (encerrando → encerrada)."
            )
        return super().delete(*args, **kwargs)


class Dominio(DomainMixin):
    """Domínio/subdomínio que identifica o tenant (ex: bairro-x.app.kotaspay.com)."""

    class Meta:
        verbose_name = "domínio"
        verbose_name_plural = "domínios"


class BeneficioDaOrganizacao(models.Model):
    """Benefício estruturado (título + descrição) exibido na página pública da organização."""

    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name="beneficios",
        verbose_name="organização",
    )
    titulo = models.CharField("título do benefício", max_length=120)
    descricao = models.TextField("descrição do benefício")
    ordem = models.PositiveSmallIntegerField("ordem", default=0)

    class Meta:
        verbose_name = "benefício da organização"
        verbose_name_plural = "benefícios da organização"
        ordering = ["ordem", "id"]

    def __str__(self) -> str:
        return f"{self.organizacao} · {self.titulo}"


class ValorDaOrganizacao(models.Model):
    """Valor institucional (título + descrição) exibido na seção 'Quem somos' da página pública."""

    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name="valores",
        verbose_name="organização",
    )
    titulo = models.CharField("título do valor", max_length=120)
    descricao = models.TextField("descrição do valor", blank=True)
    ordem = models.PositiveSmallIntegerField("ordem", default=0)

    class Meta:
        verbose_name = "valor da organização"
        verbose_name_plural = "valores da organização"
        ordering = ["ordem", "id"]

    def __str__(self) -> str:
        return f"{self.organizacao} · {self.titulo}"


class HistoricoDeStatusDaOrganizacao(models.Model):
    """Registro de cada mudança de status: quem, quando e por quê (somente leitura)."""

    organizacao = models.ForeignKey(
        Organizacao, on_delete=models.PROTECT, related_name="historico_de_status"
    )
    status_anterior = models.CharField("status anterior", max_length=30, blank=True)
    status_novo = models.CharField("status novo", max_length=30)
    motivo = models.TextField("motivo")
    responsavel = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    ocorrido_em = models.DateTimeField("ocorrido em", default=timezone.now)

    class Meta:
        verbose_name = "histórico de status"
        verbose_name_plural = "histórico de status"
        ordering = ["-ocorrido_em", "-id"]

    def __str__(self) -> str:
        return f"{self.organizacao}: {self.status_anterior or '—'} → {self.status_novo}"


class FaseDaEtapa(models.TextChoices):
    PROVISIONAMENTO = "provisionamento", "Provisionamento"
    ATIVACAO = "ativacao", "Ativação"


class StatusDaEtapa(models.TextChoices):
    PENDENTE = "pendente", "Pendente"
    EM_EXECUCAO = "em_execucao", "Em execução"
    CONCLUIDA = "concluida", "Concluída"
    FALHOU = "falhou", "Falhou"


class EtapaDeProvisionamento(models.Model):
    """Uma etapa (idempotente) do provisionamento ou da ativação de uma organização."""

    organizacao = models.ForeignKey(Organizacao, on_delete=models.PROTECT, related_name="etapas")
    fase = models.CharField("fase", max_length=20, choices=FaseDaEtapa.choices)
    codigo = models.CharField("código", max_length=60)
    ordem = models.PositiveSmallIntegerField("ordem")
    status = models.CharField(
        "status", max_length=20, choices=StatusDaEtapa.choices, default=StatusDaEtapa.PENDENTE
    )
    tentativas = models.PositiveSmallIntegerField("tentativas", default=0)
    iniciada_em = models.DateTimeField("iniciada em", null=True, blank=True)
    finalizada_em = models.DateTimeField("finalizada em", null=True, blank=True)
    erro = models.TextField("erro", blank=True)
    dados_da_etapa = models.JSONField("dados da etapa", default=dict, blank=True)

    class Meta:
        verbose_name = "etapa de provisionamento"
        verbose_name_plural = "etapas de provisionamento"
        ordering = ["organizacao_id", "fase", "ordem"]
        constraints = [
            models.UniqueConstraint(
                fields=["organizacao", "fase", "codigo"], name="etapa_unica_por_organizacao_e_fase"
            )
        ]

    def __str__(self) -> str:
        return f"{self.organizacao} · {self.fase} · {self.codigo} · {self.status}"
