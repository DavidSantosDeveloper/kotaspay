from django.contrib.auth.models import AbstractUser


class Usuario(AbstractUser):
    """
    Usuário GLOBAL da plataforma (vive no schema público).

    Uma mesma pessoa pode ter vínculo com várias organizações, com papéis diferentes,
    usando um único login (o vínculo mora em apps/acessos). Modelo customizado desde o
    início: trocar o modelo de usuário depois é muito custoso no Django.
    Fica em app próprio, sem dependências, para evitar ciclos entre migrações.
    """

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"
