from apps.acessos.models import VinculoComOrganizacao


def usuario_tem_vinculo_ativo(usuario, organizacao) -> bool:
    return VinculoComOrganizacao.objects.filter(
        usuario=usuario, organizacao_id=organizacao.pk, ativo=True
    ).exists()


def papel_do_usuario_na_organizacao(usuario, organizacao):
    return (
        VinculoComOrganizacao.objects.filter(usuario=usuario, organizacao_id=organizacao.pk, ativo=True)
        .values_list("papel", flat=True)
        .first()
    )
