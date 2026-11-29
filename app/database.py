import os
import sqlite3
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import QueuePool

from app.services.filtros import normalizar_texto

RAIZ = Path(__file__).resolve().parents[1]
BANCO_PADRAO = RAIZ / "data/processed/curada_v2_1/biodessert_v2_1.db"
VARIAVEL_BANCO = "BIODESSERT_DB_PATH"
CAMINHO_BANCO = Path(os.environ.get(VARIAVEL_BANCO) or BANCO_PADRAO).expanduser().resolve()


def abrir_banco():
    if not CAMINHO_BANCO.is_file():
        raise FileNotFoundError(
            f"Banco BioDessert indisponível: {CAMINHO_BANCO}. "
            f"Restaure a base ou configure {VARIAVEL_BANCO}."
        )
    return sqlite3.connect(
        f"{CAMINHO_BANCO.as_uri()}?mode=ro", uri=True, check_same_thread=False
    )


engine = create_engine("sqlite://", creator=abrir_banco, poolclass=QueuePool)


def registrar_funcoes_sqlite(conexao, _):
    conexao.create_function("biodessert_normalizar", 1, normalizar_texto, deterministic=True)


event.listen(engine, "connect", registrar_funcoes_sqlite)
SessionLocal = sessionmaker(autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    if not CAMINHO_BANCO.is_file():
        raise HTTPException(503, "Catálogo de referência indisponível.")
    with SessionLocal() as db:
        yield db
