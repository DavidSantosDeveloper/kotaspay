"""
Único lugar do projeto onde se troca o schema ativo.

Regra: código de negócio NUNCA chama `connection.set_schema` diretamente;
usa estes gerenciadores de contexto. Assim a troca (e a volta ao schema
anterior, mesmo em exceção) fica concentrada e auditável.
"""

from contextlib import contextmanager

from django_tenants.utils import get_public_schema_name, schema_context


@contextmanager
def no_schema_publico():
    """Executa o bloco no schema `public` (organizações, usuários, vínculos, resumos)."""
    with schema_context(get_public_schema_name()):
        yield


@contextmanager
def no_schema_da_organizacao(organizacao):
    """Executa o bloco no schema da organização informada (dados do tenant)."""
    nome_do_schema = organizacao.schema_name
    if nome_do_schema == get_public_schema_name():
        raise ValueError("A organização do schema público não possui dados de tenant.")
    with schema_context(nome_do_schema):
        yield
