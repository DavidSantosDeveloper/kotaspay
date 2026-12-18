from wagtail import blocks
from wagtail.embeds.blocks import EmbedBlock
from wagtail.images.blocks import ImageChooserBlock

# Conjunto completo de ferramentas de formatação para os editores de texto do blog
RECURSOS_RICHTEXT_EDITOR = [
    "bold",
    "italic",
    "strikethrough",
    "cor_verde",
    "cor_azul",
    "cor_cinza",
    "marca_amarela",
    "marca_verde",
    "texto_destaque",
    "ul",
    "ol",
    "link",
    "document-link",
    "blockquote",
    "code",
    "h3",
    "h4",
]


class BlocoChamadaAcao(blocks.StructBlock):
    """
    Bloco de Call To Action (CTA) para conversão e engajamento.
    Permite definir título, texto, texto do botão e URL ou âncora de destino.
    """
    titulo = blocks.CharBlock(required=True, label="Título do CTA", max_length=120)
    descricao = blocks.TextBlock(required=False, label="Descrição", rows=3)
    texto_do_botao = blocks.CharBlock(required=True, label="Texto do Botão", max_length=60, default="Fale com Nossos Especialistas")
    url_do_botao = blocks.CharBlock(required=True, label="URL ou Link do Botão", default="/contato/")

    class Meta:
        template = "blog/blocos/bloco_cta.html"
        icon = "pick"
        label = "Chamada para Ação (CTA)"


class BlocoCitacao(blocks.StructBlock):
    """
    Bloco de Citação / Destaque de fala de especialistas ou clientes.
    """
    texto = blocks.TextBlock(required=True, label="Texto da Citação")
    autor = blocks.CharBlock(required=False, label="Autor ou Fonte", max_length=100)
    cargo_ou_organizacao = blocks.CharBlock(required=False, label="Cargo / Organização", max_length=120)

    class Meta:
        template = "blog/blocos/bloco_citacao.html"
        icon = "openquote"
        label = "Citação / Destaque"


class BlocoDestaqueAlerta(blocks.StructBlock):
    """
    Bloco de nota, dica importante ou aviso temático.
    """
    tipo = blocks.ChoiceBlock(
        choices=[
            ("informativo", "Informativo / Dica (Azul)"),
            ("atencao", "Atenção / Importante (Amarelo)"),
            ("sucesso", "Boas Práticas / Sucesso (Verde)"),
        ],
        default="informativo",
        label="Tipo do Destaque",
    )
    titulo = blocks.CharBlock(required=False, label="Título do Alerta", max_length=100)
    conteudo = blocks.RichTextBlock(label="Conteúdo", features=RECURSOS_RICHTEXT_EDITOR)

    class Meta:
        template = "blog/blocos/bloco_alerta.html"
        icon = "warning"
        label = "Caixa de Alerta / Dica"


class BlocoImagemAvancada(blocks.StructBlock):
    """
    Bloco de Imagem com controle de dimensão e alinhamento visual intuitivo.
    """
    imagem = ImageChooserBlock(required=True, label="Selecione a Imagem")
    legenda = blocks.CharBlock(required=False, label="Legenda da Imagem", max_length=150)
    tamanho = blocks.ChoiceBlock(
        choices=[
            ("padrao", "Largura Padrão do Texto (Centralizada)"),
            ("larga", "Largura Expandida (Destaque Visual)"),
            ("tela_cheia", "Largura Total (Full Width)"),
            ("esquerda", "Compacta à Esquerda (Texto flui ao redor)"),
            ("direita", "Compacta à Direita (Texto flui ao redor)"),
        ],
        default="padrao",
        label="Dimensão e Disposição da Imagem",
    )

    class Meta:
        template = "blog/blocos/bloco_imagem.html"
        icon = "image"
        label = "Imagem (com Dimensionamento e Posição)"


class BlocoVideoAvancado(blocks.StructBlock):
    """
    Bloco de Vídeo com controle de proporção e largura.
    """
    url_do_video = EmbedBlock(required=True, label="URL do Vídeo (YouTube, Vimeo, etc.)")
    legenda = blocks.CharBlock(required=False, label="Legenda ou Descrição do Vídeo", max_length=150)
    largura = blocks.ChoiceBlock(
        choices=[
            ("padrao", "Largura Normal"),
            ("larga", "Largura Expandida"),
        ],
        default="padrao",
        label="Tamanho do Player",
    )

    class Meta:
        template = "blog/blocos/bloco_video.html"
        icon = "media"
        label = "Vídeo Incorporado (com Tamanho)"


class BlocoDuasColunas(blocks.StructBlock):
    """
    Bloco de 2 Colunas lado a lado: ideal para comparar textos, listar benefícios ou mesclar imagem e texto.
    """
    coluna_esquerda = blocks.RichTextBlock(label="Conteúdo da Coluna Esquerda", features=RECURSOS_RICHTEXT_EDITOR)
    coluna_direita = blocks.RichTextBlock(label="Conteúdo da Coluna Direita", features=RECURSOS_RICHTEXT_EDITOR)

    class Meta:
        template = "blog/blocos/bloco_duas_colunas.html"
        icon = "table"
        label = "Layout em 2 Colunas (Lado a Lado)"


class BlocoListaDestaques(blocks.StructBlock):
    """
    Bloco dedicado para listas com marcadores, tópicos, sinais e checklists.
    """
    titulo = blocks.CharBlock(required=False, label="Título da Lista (opcional)", max_length=120)
    estilo_marcador = blocks.ChoiceBlock(
        choices=[
            ("check_verde", "Checkmark Verde KotasPay (✓)"),
            ("bullet_moderno", "Marcador Redondo Moderno (•)"),
            ("numerada", "Numeração Destacada (1, 2, 3...)"),
            ("alerta", "Ícone de Atenção / Sinais (!)"),
        ],
        default="check_verde",
        label="Estilo do Marcador",
    )
    itens = blocks.ListBlock(
        blocks.RichTextBlock(
            label="Item da lista",
            features=["bold", "italic", "link", "cor_verde", "cor_azul", "marca_amarela"],
        ),
        label="Itens da Lista",
    )

    class Meta:
        template = "blog/blocos/bloco_lista.html"
        icon = "list-ul"
        label = "Lista com Marcadores / Checklist"


class BlocoTextoImagem(blocks.StructBlock):
    """
    Bloco moderno combinando Imagem e Texto lado a lado com escolha de lado e proporção.
    """
    imagem = ImageChooserBlock(required=True, label="Imagem")
    legenda = blocks.CharBlock(required=False, label="Legenda da Imagem (opcional)", max_length=150)
    posicao_da_imagem = blocks.ChoiceBlock(
        choices=[
            ("esquerda", "Imagem à Esquerda / Texto à Direita"),
            ("direita", "Texto à Esquerda / Imagem à Direita"),
        ],
        default="esquerda",
        label="Disposição dos Elementos",
    )
    proporcao = blocks.ChoiceBlock(
        choices=[
            ("equilibrado", "Metade / Metade (50% e 50%)"),
            ("imagem_pequena", "Imagem Compacta (35%) e Texto Maior (65%)"),
            ("imagem_grande", "Imagem em Destaque (55%) e Texto Compacto (45%)"),
        ],
        default="equilibrado",
        label="Proporção da Imagem e Texto",
    )
    conteudo = blocks.RichTextBlock(
        label="Texto Formatado",
        features=RECURSOS_RICHTEXT_EDITOR,
    )

    class Meta:
        template = "blog/blocos/bloco_texto_imagem.html"
        icon = "placeholder"
        label = "Combinação Texto + Imagem Lado a Lado"


class BlocoConteudoStream(blocks.StreamBlock):
    """
    StreamBlock modular e flexível para montagem visual no-code de artigos.
    Permite arrastar, reordenar, dimensionar e escolher elementos livremente.
    """
    paragrafo = blocks.RichTextBlock(
        label="Texto Formatado / Parágrafo / Listas",
        features=RECURSOS_RICHTEXT_EDITOR,
        icon="doc-full",
    )
    lista_marcador = BlocoListaDestaques()
    imagem = BlocoImagemAvancada()
    texto_e_imagem = BlocoTextoImagem()
    video = BlocoVideoAvancado()
    subtitulo = blocks.CharBlock(
        label="Subtítulo / Seção H2",
        classname="title",
        icon="title",
        max_length=180,
    )
    subtitulo_menor = blocks.CharBlock(
        label="Intertítulo H3",
        icon="title",
        max_length=180,
    )
    duas_colunas = BlocoDuasColunas()
    citacao = BlocoCitacao()
    alerta = BlocoDestaqueAlerta()
    chamada_acao = BlocoChamadaAcao()

    class Meta:
        label = "Conteúdo do Artigo"
