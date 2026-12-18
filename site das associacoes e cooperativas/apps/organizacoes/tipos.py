from django.db import models


class TipoDeOrganizacao(models.TextChoices):
    ASSOCIACAO = "associacao", "Associação"
    COOPERATIVA = "cooperativa", "Cooperativa"
    # Usado SOMENTE pelo registro do schema público (domínio base da plataforma).
    PLATAFORMA = "plataforma", "Plataforma KotasPay (schema público)"


class StatusDaOrganizacao(models.TextChoices):
    PROVISIONANDO = "provisionando", "Provisionando"
    FALHA_NO_PROVISIONAMENTO = "falha_no_provisionamento", "Falha no provisionamento"
    DEMONSTRACAO = "demonstracao", "Demonstração"
    DEMONSTRACAO_EXPIRADA = "demonstracao_expirada", "Demonstração expirada"
    ATIVANDO = "ativando", "Ativando"
    ATIVA = "ativa", "Ativa"
    SUSPENSA = "suspensa", "Suspensa"
    ENCERRANDO = "encerrando", "Encerrando"
    ENCERRADA = "encerrada", "Encerrada"
