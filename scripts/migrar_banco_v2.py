import argparse
import csv
import sqlite3
from contextlib import closing
from datetime import datetime
from math import isfinite
from pathlib import Path

from sqlalchemy.dialects import sqlite
from sqlalchemy.schema import CreateIndex, CreateTable

from app.database import BANCO_V2_0
from app.models.produto import Produto

TABELA = Produto.__table__
CAMPOS = {coluna.name: coluna for coluna in TABELA.columns if coluna.name != "id"}
CSV = BANCO_V2_0.parent / "processed/base_consolidada_v2.csv"


def ler_registros(arquivo):
    with arquivo.open(encoding="utf-8-sig", newline="") as origem:
        leitor = csv.DictReader(origem)
        cabecalho = leitor.fieldnames or []
        if len(cabecalho) != len(CAMPOS) or set(cabecalho) != set(CAMPOS):
            raise ValueError("O CSV deve conter os 90 campos da base consolidada v2.")
        registros = []
        codigos = set()
        for linha in leitor:
            if None in linha or any(valor is None for valor in linha.values()):
                raise ValueError(f"Linha {leitor.line_num} com número de campos incorreto.")
            codigo = linha["codigo_barras"].strip()
            if not codigo or codigo in codigos:
                raise ValueError(f"Código de barras vazio ou duplicado na linha {leitor.line_num}.")
            codigos.add(codigo)
            linha["codigo_barras"] = codigo
            registros.append(tuple(converter(linha[campo], coluna) for campo, coluna in CAMPOS.items()))
        if not registros:
            raise ValueError("O CSV não contém produtos.")
        return registros, codigos


def converter(valor, coluna):
    if valor == "":
        return None
    tipo = coluna.type.python_type
    if tipo is bool:
        return {"true": 1, "false": 0}[valor.casefold()]
    if tipo is float:
        numero = float(valor)
        if not isfinite(numero):
            raise ValueError(f"Valor não finito em {coluna.name}.")
        return numero
    return valor


def importar(arquivo, banco):
    registros, codigos = ler_registros(arquivo)
    banco.parent.mkdir(parents=True, exist_ok=True)
    existente = banco.exists()
    dialeto = sqlite.dialect()
    with closing(sqlite3.connect(banco)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if existente:
            pasta = banco.parent / "backups"
            pasta.mkdir(exist_ok=True)
            backup = pasta / f"{banco.stem}_{datetime.now():%Y%m%d_%H%M%S_%f}.db"
            with closing(sqlite3.connect(f"{banco.resolve().as_uri()}?mode=ro", uri=True)) as origem:
                with closing(sqlite3.connect(backup)) as destino:
                    origem.backup(destino)
            print(f"Backup em {backup}")

        db.execute(str(CreateTable(TABELA, if_not_exists=True).compile(dialect=dialeto)))
        atuais = {registro[1] for registro in db.execute("PRAGMA table_info(produtos)")}
        for nome, coluna in CAMPOS.items():
            if nome not in atuais:
                tipo = coluna.type.compile(dialect=dialeto)
                db.execute(f'ALTER TABLE produtos ADD COLUMN "{nome}" {tipo}')
        for indice in sorted(TABELA.indexes, key=lambda item: item.name):
            db.execute(str(CreateIndex(indice, if_not_exists=True).compile(dialect=dialeto)))

        anteriores = {registro[0] for registro in db.execute("SELECT codigo_barras FROM produtos")}
        nomes = ", ".join(f'"{campo}"' for campo in CAMPOS)
        parametros = ", ".join("?" for _ in CAMPOS)
        atualizacoes = ", ".join(
            f'"{campo}" = excluded."{campo}"' for campo in CAMPOS if campo != "codigo_barras"
        )
        db.executemany(
            f"INSERT INTO produtos ({nomes}) VALUES ({parametros}) "
            f"ON CONFLICT(codigo_barras) DO UPDATE SET {atualizacoes}",
            registros,
        )
        resultado = db.execute("PRAGMA integrity_check").fetchall()
        if resultado != [("ok",)]:
            raise ValueError(f"Falha na verificação de integridade: {resultado}")
        total = db.execute("SELECT count(*) FROM produtos").fetchone()[0]

    print(f"{len(codigos - anteriores)} inseridos, {len(codigos & anteriores)} atualizados, {total} no banco.")


def main():
    parser = argparse.ArgumentParser(description="Importa a base consolidada v2 para SQLite.")
    parser.add_argument("--csv", type=Path, default=CSV)
    parser.add_argument("--banco", type=Path, required=True, help="SQLite de destino da importação.")
    args = parser.parse_args()
    importar(args.csv, args.banco)


if __name__ == "__main__":
    main()
