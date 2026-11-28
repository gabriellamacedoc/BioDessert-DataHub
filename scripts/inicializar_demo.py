"""Cria esquemas vazios para executar o aplicativo sem arquivos locais da pesquisa."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

from sqlalchemy import create_engine

from app.database import Base
from app.models.produto import Produto  # Registra o modelo nos metadados SQLAlchemy.
from app.services.evidencias import CAMPOS_CLASSES, CAMPOS_ESTUDO, CAMPOS_RESULTADO, TABELAS
from scripts.consolidar_estavel import montar


def criar(destino):
    destino.mkdir(mode=0o700, parents=True, exist_ok=False)
    engine = create_engine("sqlite:///" + str(destino / "produtos.db"))
    try:
        Base.metadata.create_all(engine, tables=[Produto.__table__])
    finally:
        engine.dispose()
    with closing(sqlite3.connect(destino / "evidencias.db")) as db, db:
        for tabela in TABELAS:
            campos = CAMPOS_ESTUDO if tabela == "estudos_cientificos" else (
                CAMPOS_CLASSES if tabela == "classes_tematicas" else CAMPOS_RESULTADO
            )
            colunas = ", ".join(f'"{c}"' for c in sorted(campos))
            db.execute(f'CREATE TABLE "{tabela}" ({colunas})')
    montar(destino / "consolidado")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    criar(parser.parse_args().destino.resolve())
