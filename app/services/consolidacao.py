"""Acesso somente leitura à distribuição estável local."""
import hashlib
import json
import os
import sqlite3
from contextlib import closing
from functools import lru_cache
from pathlib import Path

from app.database import RAIZ

VARIAVEL = "BIODESSERT_RELEASE_PATH"
PADRAO = RAIZ / "data/processed/estavel_20261127"
ARQUIVO = "consolidado.db"
FILTROS = {
    "ciencia": ("estudo", "unidade"),
    "consumo": ("codigo_usda",),
    "catalogo": ("categoria",),
    "mercado": ("marca",),
    "avaliacoes": ("categoria",),
}


class ConsolidacaoIndisponivel(Exception):
    pass


def pasta():
    return Path(os.getenv(VARIAVEL) or PADRAO).expanduser().resolve()


def abrir(banco):
    db = sqlite3.connect(f"{banco.as_uri()}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


@lru_cache(maxsize=4)
def verificar(raiz, versao_arquivos):
    manifesto = json.loads((raiz / "manifesto.json").read_text(encoding="utf-8"))
    if manifesto["estado"] not in {"estavel", "demonstracao"} or manifesto["esquema"] != 1:
        raise ValueError("Esquema da distribuição incompatível")
    banco = raiz / ARQUIVO
    with banco.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != manifesto["sha256"]:
            raise ValueError("SHA-256 do banco consolidado divergente")
    with closing(abrir(banco)) as db:
        if db.execute("PRAGMA user_version").fetchone()[0] != 1:
            raise ValueError("Esquema SQLite incompatível")
        for tabela, filtros in FILTROS.items():
            campos = ", ".join(("id", *filtros))
            db.execute(f"SELECT {campos} FROM {tabela} LIMIT 0")
    return manifesto


def carregar():
    raiz = pasta()
    try:
        assinatura = tuple((st.st_size, st.st_mtime_ns, st.st_ino)
                           for st in ((raiz / nome).stat() for nome in (ARQUIVO, "manifesto.json")))
        return raiz / ARQUIVO, verificar(raiz, assinatura)
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as erro:
        raise ConsolidacaoIndisponivel from erro


def consultar(tabela, filtros, limite, offset):
    banco, _ = carregar()
    campos = [k for k in FILTROS[tabela] if filtros.get(k) is not None]
    where = " AND ".join(f"{c} = ? COLLATE NOCASE" for c in campos)
    condicao = f" WHERE {where}" if where else ""
    valores = tuple(filtros[c] for c in campos)
    try:
        with closing(abrir(banco)) as db:
            total = db.execute(f"SELECT count(*) FROM {tabela}{condicao}", valores).fetchone()[0]
            itens = [dict(row) for row in db.execute(
                f"SELECT * FROM {tabela}{condicao} ORDER BY id LIMIT ? OFFSET ?",
                (*valores, limite, offset),
            )]
    except sqlite3.Error as erro:
        raise ConsolidacaoIndisponivel from erro
    return {"total": total, "limite": limite, "offset": offset, "itens": itens}
