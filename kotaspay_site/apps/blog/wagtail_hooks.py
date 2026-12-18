from django.utils.safestring import mark_safe
from wagtail import hooks
import wagtail.admin.rich_text.editors.draftail.features as draftail_features
from wagtail.admin.rich_text.converters.html_to_contentstate import (
    InlineStyleElementHandler,
)
from wagtail.snippets.models import register_snippet
from apps.blog.models import CategoriaDoBlog

register_snippet(CategoriaDoBlog)


@hooks.register("register_rich_text_features")
def registrar_recursos_rich_text(features):
    """
    Registra estilos de cores, marca-texto e destaques de texto para o editor Draftail do Wagtail.
    """
    # 1. Cor Verde KotasPay
    features.register_editor_plugin(
        "draftail",
        "cor_verde",
        draftail_features.InlineStyleFeature({
            "type": "COR_VERDE",
            "icon": "circle",
            "description": "Texto Verde KotasPay",
            "style": {"color": "#0FA968", "fontWeight": "600"},
        })
    )
    features.register_converter_rule(
        "contentstate",
        "cor_verde",
        {
            "from_database_format": {"span[class~=texto-verde]": InlineStyleElementHandler("COR_VERDE")},
            "to_database_format": {"style_map": {"COR_VERDE": {"element": "span", "props": {"class": "texto-verde"}}}},
        }
    )

    # 2. Cor Azul Institucional KotasPay
    features.register_editor_plugin(
        "draftail",
        "cor_azul",
        draftail_features.InlineStyleFeature({
            "type": "COR_AZUL",
            "icon": "circle",
            "description": "Texto Azul KotasPay",
            "style": {"color": "#0B1F33", "fontWeight": "600"},
        })
    )
    features.register_converter_rule(
        "contentstate",
        "cor_azul",
        {
            "from_database_format": {"span[class~=texto-azul]": InlineStyleElementHandler("COR_AZUL")},
            "to_database_format": {"style_map": {"COR_AZUL": {"element": "span", "props": {"class": "texto-azul"}}}},
        }
    )

    # 3. Cor Cinza Editorial
    features.register_editor_plugin(
        "draftail",
        "cor_cinza",
        draftail_features.InlineStyleFeature({
            "type": "COR_CINZA",
            "icon": "circle",
            "description": "Texto Cinza Editorial",
            "style": {"color": "#667085"},
        })
    )
    features.register_converter_rule(
        "contentstate",
        "cor_cinza",
        {
            "from_database_format": {"span[class~=texto-cinza]": InlineStyleElementHandler("COR_CINZA")},
            "to_database_format": {"style_map": {"COR_CINZA": {"element": "span", "props": {"class": "texto-cinza"}}}},
        }
    )

    # 4. Marca-texto Amarelo
    features.register_editor_plugin(
        "draftail",
        "marca_amarela",
        draftail_features.InlineStyleFeature({
            "type": "MARCA_AMARELA",
            "icon": "edit",
            "description": "Marca-texto Amarelo",
            "style": {"backgroundColor": "#FEF0C7", "padding": "2px 4px", "borderRadius": "4px"},
        })
    )
    features.register_converter_rule(
        "contentstate",
        "marca_amarela",
        {
            "from_database_format": {"mark[class~=marca-amarela]": InlineStyleElementHandler("MARCA_AMARELA")},
            "to_database_format": {"style_map": {"MARCA_AMARELA": {"element": "mark", "props": {"class": "marca-amarela"}}}},
        }
    )

    # 5. Marca-texto Verde
    features.register_editor_plugin(
        "draftail",
        "marca_verde",
        draftail_features.InlineStyleFeature({
            "type": "MARCA_VERDE",
            "icon": "edit",
            "description": "Marca-texto Verde",
            "style": {"backgroundColor": "#E6F7EF", "color": "#08663E", "padding": "2px 4px", "borderRadius": "4px"},
        })
    )
    features.register_converter_rule(
        "contentstate",
        "marca_verde",
        {
            "from_database_format": {"mark[class~=marca-verde]": InlineStyleElementHandler("MARCA_VERDE")},
            "to_database_format": {"style_map": {"MARCA_VERDE": {"element": "mark", "props": {"class": "marca-verde"}}}},
        }
    )

    # 6. Texto Destaque (Lead)
    features.register_editor_plugin(
        "draftail",
        "texto_destaque",
        draftail_features.InlineStyleFeature({
            "type": "TEXTO_DESTAQUE",
            "icon": "pick",
            "description": "Texto em Destaque (Lead/Tamanho Maior)",
            "style": {"fontSize": "1.2rem", "lineHeight": "1.6", "color": "#1D2939"},
        })
    )
    features.register_converter_rule(
        "contentstate",
        "texto_destaque",
        {
            "from_database_format": {"span[class~=texto-destaque]": InlineStyleElementHandler("TEXTO_DESTAQUE")},
            "to_database_format": {"style_map": {"TEXTO_DESTAQUE": {"element": "span", "props": {"class": "texto-destaque"}}}},
        }
    )

    # Incluir por padrão nas features do Wagtail
    novos_estilos = [
        "cor_verde",
        "cor_azul",
        "cor_cinza",
        "marca_amarela",
        "marca_verde",
        "texto_destaque",
        "strikethrough",
    ]
    for estilo in novos_estilos:
        if estilo not in features.default_features:
            features.default_features.append(estilo)


@hooks.register("insert_global_admin_css")
def css_personalizado_admin_editor():
    """
    Injeta regras CSS para visualização imediata das cores, marcadores e estilos dentro do editor Wagtail.
    """
    return mark_safe("""
        <style>
            /* Destaques visuais dentro do editor Draftail */
            .Draftail-Editor .texto-verde, [data-draftail-editor] .texto-verde { color: #0FA968 !important; font-weight: 600; }
            .Draftail-Editor .texto-azul, [data-draftail-editor] .texto-azul { color: #0B1F33 !important; font-weight: 600; }
            .Draftail-Editor .texto-cinza, [data-draftail-editor] .texto-cinza { color: #667085 !important; }
            .Draftail-Editor .marca-amarela, [data-draftail-editor] .marca-amarela { background-color: #FEF0C7 !important; padding: 2px 4px; border-radius: 4px; color: #101828 !important; }
            .Draftail-Editor .marca-verde, [data-draftail-editor] .marca-verde { background-color: #E6F7EF !important; color: #08663E !important; padding: 2px 4px; border-radius: 4px; }
            .Draftail-Editor .texto-destaque, [data-draftail-editor] .texto-destaque { font-size: 1.2rem !important; line-height: 1.6 !important; font-weight: 500; }
            
            /* Visualização nítida de listas com marcadores dentro do editor */
            .Draftail-Editor ul, [data-draftail-editor] ul { list-style: disc outside !important; padding-left: 2rem !important; margin: 1rem 0 !important; }
            .Draftail-Editor ol, [data-draftail-editor] ol { list-style: decimal outside !important; padding-left: 2rem !important; margin: 1rem 0 !important; }
            .Draftail-Editor li, [data-draftail-editor] li { margin-bottom: 0.4rem !important; line-height: 1.6 !important; }

            /* Ícones da barra de ferramentas do Draftail */
            [name="COR_VERDE"] svg { fill: #0FA968 !important; color: #0FA968 !important; }
            [name="COR_AZUL"] svg { fill: #0B1F33 !important; color: #0B1F33 !important; }
            [name="COR_CINZA"] svg { fill: #667085 !important; color: #667085 !important; }
            [name="MARCA_AMARELA"] svg { fill: #EAAA08 !important; color: #EAAA08 !important; }
            [name="MARCA_VERDE"] svg { fill: #12B76A !important; color: #12B76A !important; }
        </style>
    """)
