"""Gera um pacote candidato com os campos agregados da cópia científica auditada."""

import argparse
import base64
import hashlib
import os
import sqlite3
from pathlib import Path

from app.services import evidencias

SHA256_HOMOLOGADO = "142a4ea2ad67e06747fa39aa232ee354c17d318675a884fa871869abc87db0c4"


def preparar(origem: Path) -> bytes:
    conteudo = origem.read_bytes()
    if hashlib.sha256(conteudo).hexdigest() != SHA256_HOMOLOGADO:
        raise ValueError("A origem difere da cópia científica auditada em 02/12/2026.")
    src = sqlite3.connect(":memory:")
    destino = sqlite3.connect(":memory:")
    try:
        src.deserialize(conteudo)
        for tabela in evidencias.TABELAS:
            campos = (
                evidencias.CAMPOS_ESTUDO if tabela == "estudos_cientificos"
                else evidencias.CAMPOS_CLASSES if tabela == "classes_tematicas"
                else evidencias.CAMPOS_RESULTADO
            )
            colunas = [(nome, tipo) for _, nome, tipo, *_ in src.execute(f'PRAGMA table_info("{tabela}")')
                       if nome in campos]
            if {nome for nome, _ in colunas} != campos:
                raise ValueError(f"Campos agregados ausentes em {tabela}.")
            definicoes = ", ".join(f'"{nome}" {tipo}' for nome, tipo in colunas)
            selecao = ", ".join(f'"{nome}"' for nome, _ in colunas)
            marcadores = ", ".join("?" for _ in colunas)
            destino.execute(f'CREATE TABLE "{tabela}" ({definicoes})')
            destino.executemany(f'INSERT INTO "{tabela}" VALUES ({marcadores})',
                                src.execute(f'SELECT {selecao} FROM "{tabela}" ORDER BY id'))
        destino.commit()
        return destino.serialize()
    finally:
        src.close()
        destino.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path, help="Novo arquivo .b64 fora do Git")
    args = parser.parse_args()
    sqlite = preparar(evidencias.BANCO)
    dados = base64.b64encode(sqlite)
    fd = os.open(args.destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as arquivo:
        arquivo.write(dados)
    print(f"Pacote candidato: {len(dados)} bytes em Base64.")
    print("SHA-256 do SQLite:", hashlib.sha256(sqlite).hexdigest())


if __name__ == "__main__":
    main()
