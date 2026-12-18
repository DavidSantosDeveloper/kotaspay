from django.db import models
from django.utils import timezone
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from modelcluster.fields import ParentalKey
from modelcluster.contrib.taggit import ClusterTaggableManager
from taggit.models import TaggedItemBase
from wagtail.models import Page, Orderable
from wagtail.fields import StreamField
from wagtail.admin.panels import (
    FieldPanel,
    MultiFieldPanel,
    InlinePanel,
    TabbedInterface,
    ObjectList,
    TitleFieldPanel,
)
from wagtail.search import index

from apps.blog.blocos import BlocoConteudoStream


class TagDoArtigo(TaggedItemBase):
    """
    Tags associadas a artigos do blog institucional.
    """
    content_object = ParentalKey(
        "ArtigoDoBlog",
        related_name="tagged_items",
        on_delete=models.CASCADE,
    )


class CategoriaDoBlog(models.Model):
    """
    Categorias temáticas para os artigos (ex: Gestão Financeira, Cooperativismo, Inadimplência, etc.).
    """
    nome = models.CharField(max_length=80, unique=True, verbose_name="Nome da Categoria")
    slug = models.SlugField(max_length=80, unique=True, verbose_name="Identificador (slug)")
    descricao = models.TextField(blank=True, verbose_name="Descrição da Categoria")

    class Meta:
        verbose_name = "Categoria de Blog"
        verbose_name_plural = "Categorias de Blog"
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class PaginaDoIndiceDoBlog(Page):
    """
    Página inicial / listagem do blog institucional KotasPay.
    Gera a listagem com paginação, filtros por categoria e busca.
    """
    subtitulo = models.CharField(
        max_length=255,
        blank=True,
        default="Artigos, novidades, boas práticas e inteligência financeira para associações e cooperativas.",
        verbose_name="Subtítulo da Listagem",
    )
    itens_por_pagina = models.PositiveIntegerField(
        default=9,
        verbose_name="Artigos por página",
    )

    content_panels = Page.content_panels + [
        FieldPanel("subtitulo"),
        FieldPanel("itens_por_pagina"),
    ]

    subpage_types = ["blog.ArtigoDoBlog"]
    parent_page_types = ["wagtailcore.Page"]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        artigos = ArtigoDoBlog.objects.live().descendant_of(self).order_by("-data_de_publicacao")

        categoria_slug = request.GET.get("categoria")
        if categoria_slug:
            artigos = artigos.filter(categoria__slug=categoria_slug)

        termo_busca = request.GET.get("busca")
        if termo_busca:
            artigos = artigos.search(termo_busca)

        paginador = Paginator(artigos, self.itens_por_pagina)
        pagina = request.GET.get("pagina")
        try:
            artigos_paginados = paginador.page(pagina)
        except PageNotAnInteger:
            artigos_paginados = paginador.page(1)
        except EmptyPage:
            artigos_paginados = paginador.page(paginador.num_pages)

        context["artigos"] = artigos_paginados
        context["categorias"] = CategoriaDoBlog.objects.all()
        context["categoria_ativa"] = categoria_slug
        context["termo_busca"] = termo_busca or ""
        return context

    class Meta:
        verbose_name = "Página de Listagem do Blog"
        verbose_name_plural = "Páginas de Listagem do Blog"


class ArtigoDoBlog(Page):
    """
    Página de Artigo / Post institucional do blog KotasPay.
    Suporta edição no-code completa através do StreamField, metadados de SEO,
    autor, categoria, tags e tempo de leitura.
    """
    subtitulo = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Resumo ou Subtítulo (visível no card e cabeçalho)",
    )
    data_de_publicacao = models.DateField(
        default=timezone.now,
        verbose_name="Data de Publicação",
    )
    autor_nome = models.CharField(
        max_length=100,
        default="Equipe KotasPay",
        verbose_name="Nome do Autor",
    )
    tempo_estimado_leitura = models.PositiveIntegerField(
        default=5,
        verbose_name="Tempo de Leitura (em minutos)",
    )
    categoria = models.ForeignKey(
        CategoriaDoBlog,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="artigos",
        verbose_name="Categoria Principal",
    )
    imagem_de_capa = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Imagem de Capa (Destaque e Open Graph)",
    )
    corpo = StreamField(
        BlocoConteudoStream(),
        use_json_field=True,
        verbose_name="Conteúdo Modular (Blocos Arrastáveis)",
    )
    tags = ClusterTaggableManager(through=TagDoArtigo, blank=True)

    search_fields = Page.search_fields + [
        index.SearchField("subtitulo"),
        index.SearchField("corpo"),
        index.FilterField("data_de_publicacao"),
    ]

    # Aba 1: Criação e Escrita Limpa (Título, Resumo, Capa e Blocos)
    painel_conteudo = [
        TitleFieldPanel("title", classname="title"),
        FieldPanel("subtitulo"),
        FieldPanel("imagem_de_capa"),
        FieldPanel("corpo"),
    ]

    # Aba 2: Informações Técnicas e de Publicação
    painel_publicacao = [
        MultiFieldPanel(
            [
                FieldPanel("data_de_publicacao"),
                FieldPanel("categoria"),
                FieldPanel("tags"),
                FieldPanel("autor_nome"),
                FieldPanel("tempo_estimado_leitura"),
            ],
            heading="Metadados Editoriais e Autoria",
        ),
    ]

    # Organização em Abas Intuitivas e Limpas no Wagtail
    edit_handler = TabbedInterface([
        ObjectList(painel_conteudo, heading="Conteúdo"),
        ObjectList(painel_publicacao, heading="Publicação & Autoria"),
        ObjectList(Page.promote_panels, heading="SEO & Redes Sociais"),
        ObjectList(Page.settings_panels, heading="Configurações"),
    ])

    parent_page_types = ["blog.PaginaDoIndiceDoBlog"]
    subpage_types = []

    class Meta:
        verbose_name = "Artigo do Blog"
        verbose_name_plural = "Artigos do Blog"
