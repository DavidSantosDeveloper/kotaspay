from config.settings.base import *  # noqa: F401,F403

DEBUG = True

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Em desenvolvimento as tarefas rodam na própria requisição (sem precisar de worker).
# Para testar o worker de verdade: CELERY_TASK_ALWAYS_EAGER=False no .env.
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=True)  # noqa: F405
