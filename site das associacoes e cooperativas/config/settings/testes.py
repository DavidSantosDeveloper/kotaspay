"""Configurações usadas pela suíte de testes (PostgreSQL real é obrigatório)."""

from config.settings.desenvolvimento import *  # noqa: F401,F403

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CELERY_TASK_ALWAYS_EAGER = True
HABILITAR_ENVIO_EMAIL = False

# Apenas na suíte de testes: permite apagar tenants no teardown (ver Organizacao.delete).
PERMITIR_EXCLUSAO_DE_ORGANIZACAO = True

# Sem manifesto de estáticos nos testes.
STORAGES = {
    "default": {"BACKEND": "django_tenants.files.storage.TenantFileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
