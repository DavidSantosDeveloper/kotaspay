"""
Roteamento raiz do projeto.

'contato/' é registrado ANTES do include do app `nucleo` de propósito: o app
`nucleo` contém apenas páginas institucionais de conteúdo estático, enquanto
a captação de leads é responsabilidade isolada do app `captacao_leads`
(ver apps/captacao_leads/urls.py e ARQUITETURA.md).
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.generic import TemplateView
from wagtail.admin import urls as wagtailadmin_urls
from wagtail import urls as wagtail_urls
from wagtail.documents import urls as wagtaildocs_urls
from wagtail.contrib.sitemaps.sitemap_generator import Sitemap as WagtailSitemap

from apps.nucleo.sitemaps import SitemapEstaticoKotasPay

mapas_do_site = {
    "estatico": SitemapEstaticoKotasPay,
    "blog": WagtailSitemap,
}

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cms-admin/", include(wagtailadmin_urls)),
    path("documentos-blog/", include(wagtaildocs_urls)),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": mapas_do_site},
        name="sitemap",
    ),
    path(
        "robots.txt",
        TemplateView.as_view(template_name="robots.txt", content_type="text/plain"),
        name="robots_txt",
    ),
    path("contato/", include("apps.captacao_leads.urls")),
    path("", include("apps.nucleo.urls")),
    # Wagtail gerencia o blog e páginas sob sua hierarquia (ex: /blog/...)
    path("", include(wagtail_urls)),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


