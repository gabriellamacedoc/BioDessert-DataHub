"""Acesso somente leitura ao acervo privado da instalação local."""
import csv
import logging
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from fastapi import HTTPException

PASTA = Path(__file__).resolve().parents[2] / "data" / "fcq"
BANCO = PASTA / "fcq.sqlite3"
DICIONARIO = PASTA / "dicionario_de_dados.csv"
DOI = "10.17632/4g5t95nnxf.2"
REFERENCIA = f"Da Cunha, D. (2021). Food Choice motives in a Brazilian sample - Food Choice Questionnaire. Mendeley Data, v2. DOI {DOI}."
log = logging.getLogger(__name__)


@contextmanager
def conectar():
    try:
        with closing(sqlite3.connect(BANCO.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            if [r[0] for r in db.execute("SELECT doi FROM fcq_fonte")] != [DOI]:
                raise sqlite3.DatabaseError("DOI diferente do acervo FCQ homologado.")
            yield db
    except (sqlite3.Error, OSError, UnicodeError, csv.Error) as erro:
        log.warning("Acervo FCQ indisponível: %s", erro)
        raise HTTPException(503, "Acervo local FCQ indisponível ou incompatível.") from erro


def consultar(db, sql, parametros=()):
    return [dict(r) for r in db.execute(sql, parametros)]


def dicionario(db):
    with DICIONARIO.open(encoding="utf-8", newline="") as arquivo:
        campos = list(csv.DictReader(arquivo))
    esquema = {(n, t, r[1]): r[2] for n, t in db.execute(
        "SELECT name,type FROM sqlite_schema WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%'"
    ) for r in db.execute('SELECT * FROM pragma_table_info(?)', (n,))}
    for campo in campos:
        if campo["tipo_dado"] == "INT":
            campo["tipo_dado"] = "INTEGER"
    chaves = {(r["relacao"], r["objeto"], r["campo"]) for r in campos}
    if (len(campos) != 168 or chaves != esquema.keys() or
            any(r["tipo_dado"] not in {"TEXT", "INTEGER", "REAL"} for r in campos) or
            sum(r["objeto"] == "table" for r in campos) != 90):
        raise sqlite3.DatabaseError("Dicionário incompatível com o esquema FCQ.")
    return campos
