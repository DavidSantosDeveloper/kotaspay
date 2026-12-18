"""
Geração dos nomes de schema e de subdomínio de cada organização.

O nome do schema é gerado automaticamente a partir do nome da organização,
com sufixo aleatório (evita colisão entre nomes parecidos) e é IMUTÁVEL
depois de criado. O nome da organização pode mudar; o schema não.
"""

import re
import secrets
from typing import Callable

from django.utils.text import slugify

PREFIXO_DO_SCHEMA = "org_"
PADRAO_DO_NOME_DO_SCHEMA = re.compile(r"^org_[a-z0-9_]{1,45}_[0-9a-f]{6}$")
PADRAO_DO_SUBDOMINIO = re.compile(r"^[a-z0-9]([a-z0-9-]{0,50}[a-z0-9])?$")
SUBDOMINIOS_RESERVADOS = {
    "www", "app", "admin", "api", "public", "publico", "painel", "login", "entrar",
    "mail", "smtp", "static", "media", "suporte", "ajuda", "blog", "site", "webhooks", "saude",
}
TENTATIVAS_MAXIMAS = 20


class NomeInvalidoErro(ValueError):
    """Nome de schema ou de subdomínio fora do padrão permitido."""


def gerar_nome_do_schema(nome_da_organizacao: str, ja_existe: Callable[[str], bool] = lambda _: False) -> str:
    base = slugify(nome_da_organizacao).replace("-", "_")[:40].strip("_") or "organizacao"
    for _ in range(TENTATIVAS_MAXIMAS):
        candidato = f"{PREFIXO_DO_SCHEMA}{base}_{secrets.token_hex(3)}"
        if not ja_existe(candidato):
            validar_nome_do_schema(candidato)
            return candidato
    raise NomeInvalidoErro("Não foi possível gerar um nome de schema único.")


def validar_nome_do_schema(nome: str) -> None:
    if not PADRAO_DO_NOME_DO_SCHEMA.match(nome) or len(nome) > 63:
        raise NomeInvalidoErro(f"Nome de schema fora do padrão: {nome!r}")


def gerar_subdominio(nome_da_organizacao: str, ja_existe: Callable[[str], bool] = lambda _: False) -> str:
    base = slugify(nome_da_organizacao)[:40].strip("-") or "organizacao"
    candidato = base
    for _ in range(TENTATIVAS_MAXIMAS):
        if candidato not in SUBDOMINIOS_RESERVADOS and not ja_existe(candidato):
            if not PADRAO_DO_SUBDOMINIO.match(candidato):
                raise NomeInvalidoErro(f"Subdomínio fora do padrão: {candidato!r}")
            return candidato
        candidato = f"{base}-{secrets.token_hex(2)}"
    raise NomeInvalidoErro("Não foi possível gerar um subdomínio único.")
