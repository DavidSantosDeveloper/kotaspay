#!/usr/bin/env python3
"""
Copia dados do ambiente LOCAL para HOMOLOGAÇÃO (ou Produção):
  1. Dump + Restore do PostgreSQL completo (schema public + todos os schemas de tenants).
  2. Atualização automática dos domínios em `organizacoes_dominio`
     (ex: `associacao-x.localhost` -> `associacao-x.hml.kotaspay.com`).
  3. Upload de todos os arquivos locais (`uploads_arquivos/`) para o SeaweedFS/S3.

Uso típico (variáveis via env ou argumentos CLI):
  python scripts/migrar_local_para_homologacao.py \
    --db-origem "postgres://kotaspay:senha@localhost:5432/kotaspay_plataforma" \
    --db-destino "postgres://kotaspay:senha@localhost:5433/kotaspay_plataforma_hml" \
    --dominio-origem "localhost" \
    --dominio-destino "hml.kotaspay.com" \
    --seaweedfs-endpoint "http://localhost:8333" \
    --seaweedfs-bucket "kotaspay-associacoes"
"""

import argparse
import mimetypes
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse


def _executar(cmd: list[str], *, env: dict | None = None) -> None:
    print(f"→ Executando: {' '.join(cmd)}")
    subprocess.run(cmd, check=True, env=env)


def copiar_banco(db_origem: str, db_destino: str) -> None:
    """Faz dump do banco de origem (todos os schemas) e restaura no banco de destino."""
    if not db_origem or not db_destino:
        raise SystemExit("Erro: --db-origem e --db-destino são obrigatórios para copiar o banco.")
    if db_origem == db_destino:
        raise SystemExit("Erro: origem e destino do banco não podem ser iguais.")

    with tempfile.NamedTemporaryFile(suffix=".sql", delete=False) as tmp:
        caminho_dump = Path(tmp.name)

    try:
        print("\n[1/3] Exportando banco local (todos os schemas)...")
        _executar([
            "pg_dump",
            "--dbname", db_origem,
            "--format=plain",
            "--clean",
            "--if-exists",
            "--no-owner",
            "--no-privileges",
            "--file", str(caminho_dump),
        ])

        print("\n[1/3] Restaurando no banco de destino...")
        _executar([
            "psql",
            "--dbname", db_destino,
            "--set", "ON_ERROR_STOP=1",
            "--file", str(caminho_dump),
        ])
        print("✓ Banco copiado com sucesso.")
    finally:
        if caminho_dump.exists():
            caminho_dump.unlink()


def atualizar_dominios(db_destino: str, dominio_origem: str, dominio_destino: str) -> None:
    """
    Atualiza a tabela `public.organizacoes_dominio` substituindo o domínio base
    de origem pelo domínio base de destino, preservando os subdomínios de cada tenant.
    """
    if dominio_origem == dominio_destino:
        print(f"\n[2/3] Domínio origem e destino iguais ({dominio_origem}); nada a alterar.")
        return

    print(f"\n[2/3] Atualizando domínios: '{dominio_origem}' → '{dominio_destino}'...")
    import psycopg2

    conn = psycopg2.connect(db_destino)
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SET search_path TO public;")
            cur.execute("SELECT id, domain, tenant_id, is_primary FROM organizacoes_dominio ORDER BY id;")
            registros = cur.fetchall()

            atualizados = 0
            sufixo_origem = f".{dominio_origem}"
            for dom_id, dominio, _tenant_id, _is_primary in registros:
                if dominio == dominio_origem:
                    novo_dominio = dominio_destino
                elif dominio.endswith(sufixo_origem):
                    prefixo = dominio[: -len(sufixo_origem)]
                    novo_dominio = f"{prefixo}.{dominio_destino}"
                else:
                    print(f"  - Mantido (não corresponde a '{dominio_origem}'): {dominio}")
                    continue

                cur.execute(
                    "UPDATE organizacoes_dominio SET domain = %s WHERE id = %s;",
                    (novo_dominio, dom_id),
                )
                print(f"  ✓ {dominio} → {novo_dominio}")
                atualizados += 1

            print(f"✓ {atualizados} domínio(s) atualizado(s).")
    finally:
        conn.close()


def enviar_arquivos_seaweedfs(
    pasta_origem: Path,
    endpoint_url: str,
    bucket: str,
    access_key: str,
    secret_key: str,
) -> None:
    """Envia recursivamente os arquivos locais (logos, mídias) para o bucket no SeaweedFS."""
    if not pasta_origem.exists():
        print(f"\n[3/3] Pasta de mídia '{pasta_origem}' não existe; pulando upload.")
        return

    arquivos = [p for p in pasta_origem.rglob("*") if p.is_file()]
    if not arquivos:
        print(f"\n[3/3] Nenhum arquivo encontrado em '{pasta_origem}'.")
        return

    print(f"\n[3/3] Enviando {len(arquivos)} arquivo(s) para SeaweedFS ({endpoint_url}/{bucket})...")
    import boto3
    from botocore.exceptions import ClientError

    s3 = boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key or "kotaspay",
        aws_secret_access_key=secret_key or "kotaspay",
    )
    try:
        s3.head_bucket(Bucket=bucket)
    except ClientError:
        s3.create_bucket(Bucket=bucket)
        print(f"  ✓ Bucket '{bucket}' criado.")

    for caminho in arquivos:
        chave = caminho.relative_to(pasta_origem).as_posix()
        content_type, _ = mimetypes.guess_type(str(caminho))
        extra = {"ContentType": content_type} if content_type else {}
        with caminho.open("rb") as fh:
            s3.put_object(Bucket=bucket, Key=chave, Body=fh, **extra)
        print(f"  ✓ {chave}")

    print("✓ Arquivos enviados ao SeaweedFS com sucesso.")


def main() -> int:
    raiz_projeto = Path(__file__).resolve().parent.parent

    parser = argparse.ArgumentParser(description="Migra banco + domínios + arquivos do local para homologação/produção.")
    parser.add_argument("--db-origem", default=os.environ.get("DATABASE_URL_ORIGEM", ""))
    parser.add_argument("--db-destino", default=os.environ.get("DATABASE_URL_DESTINO", ""))
    parser.add_argument("--dominio-origem", default=os.environ.get("DOMINIO_ORIGEM", "localhost"))
    parser.add_argument("--dominio-destino", default=os.environ.get("DOMINIO_DESTINO", "localhost"))
    parser.add_argument("--pasta-midia", default=str(raiz_projeto / "uploads_arquivos"))
    parser.add_argument("--seaweedfs-endpoint", default=os.environ.get("SEAWEEDFS_ENDPOINT_URL", "http://localhost:8333"))
    parser.add_argument("--seaweedfs-bucket", default=os.environ.get("SEAWEEDFS_BUCKET_NAME", "kotaspay-associacoes"))
    parser.add_argument("--seaweedfs-access-key", default=os.environ.get("SEAWEEDFS_ACCESS_KEY_ID", ""))
    parser.add_argument("--seaweedfs-secret-key", default=os.environ.get("SEAWEEDFS_SECRET_ACCESS_KEY", ""))
    parser.add_argument("--pular-banco", action="store_true", help="Não copia o banco (apenas domínios e/ou arquivos).")
    parser.add_argument("--pular-arquivos", action="store_true", help="Não envia arquivos para o SeaweedFS.")
    args = parser.parse_args()

    if not args.pular_banco:
        copiar_banco(args.db_origem, args.db_destino)
        atualizar_dominios(args.db_destino, args.dominio_origem, args.dominio_destino)
    elif args.db_destino and args.dominio_origem != args.dominio_destino:
        atualizar_dominios(args.db_destino, args.dominio_origem, args.dominio_destino)

    if not args.pular_arquivos:
        enviar_arquivos_seaweedfs(
            Path(args.pasta_midia),
            args.seaweedfs_endpoint,
            args.seaweedfs_bucket,
            args.seaweedfs_access_key,
            args.seaweedfs_secret_key,
        )

    print("\nMigração concluída!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
