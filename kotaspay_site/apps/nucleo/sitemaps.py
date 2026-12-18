from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class SitemapEstaticoKotasPay(Sitemap):
    """
    Sitemap para indexação das páginas públicas e institucionais da KotasPay.
    Define prioridades e periodicidade de atualização de cada rota para os motores de busca.
    """

    def items(self):
        return [
            ("nucleo:inicio", 1.0, "daily"),
            ("nucleo:solucao", 0.9, "weekly"),
            ("nucleo:para_associacoes", 0.9, "weekly"),
            ("nucleo:para_cooperativas", 0.9, "weekly"),
            ("nucleo:como_funciona", 0.8, "weekly"),
            ("nucleo:sobre", 0.7, "monthly"),
            ("captacao_leads:contato", 0.8, "monthly"),
            ("nucleo:central_de_ajuda", 0.8, "weekly"),
            ("nucleo:politica_de_privacidade", 0.3, "yearly"),
            ("nucleo:termos_de_uso", 0.3, "yearly"),
            ("nucleo:lgpd", 0.3, "yearly"),
        ]

    def location(self, item):
        return reverse(item[0])

    def priority(self, item):
        return item[1]

    def changefreq(self, item):
        return item[2]
