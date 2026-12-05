"""Leitura isolada do acervo homologado da Amazon."""
import logging
import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from fastapi import HTTPException

REFERENCIA = "https://amazon-reviews-2023.github.io/"
BANCO = Path(__file__).resolve().parents[2] / "data/amazon_piloto/etapa6/amazon_reviews.sqlite"
log = logging.getLogger(__name__)


@contextmanager
def conectar():
    try:
        arquivo = Path(os.getenv("BIODESSERT_AMAZON_DB_PATH", str(BANCO))).resolve()
        with closing(sqlite3.connect(arquivo.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA query_only=ON")
            if db.execute("PRAGMA user_version").fetchone()[0] != 1:
                raise sqlite3.DatabaseError("Versão de esquema não reconhecida.")
            if db.execute("SELECT count(*) FROM artefato_oficial WHERE codigo='avaliacoes'").fetchone()[0] != 1:
                raise sqlite3.DatabaseError("Procedência das avaliações indisponível.")
            yield db
    except (sqlite3.Error, OSError) as erro:
        log.warning("Acervo Amazon indisponível (%s).", type(erro).__name__)
        raise HTTPException(503, "Acervo local da Amazon indisponível ou incompatível.") from erro


def objetos(db):
    return dict(db.execute(
        "SELECT name,type FROM sqlite_schema WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%'"
    ))
