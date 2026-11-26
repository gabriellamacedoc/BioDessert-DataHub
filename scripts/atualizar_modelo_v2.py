import sqlite3
import shutil
import re
from pathlib import Path
from datetime import datetime

RAIZ = Path(__file__).resolve().parent.parent

BANCO = RAIZ / "data/biodessert.db"

MODELO = RAIZ / "app/models/produto.py"

SCHEMA = RAIZ / "app/schemas/produto.py"

DATA = datetime.now().strftime("%Y%m%d_%H%M%S")

BACKUP = RAIZ / "data/backups" / f"api_{DATA}"

BACKUP.mkdir(parents=True, exist_ok=True)

shutil.copy2(MODELO, BACKUP / "modelo_produto.py")
shutil.copy2(SCHEMA, BACKUP / "schema_produto.py")

with sqlite3.connect(BANCO) as conexao:

    campos = conexao.execute(
        "PRAGMA table_info(produtos)"
    ).fetchall()

if len(campos) != 91:
    raise ValueError(
        "Estrutura inesperada no banco de dados."
    )

def tipos(nome, tipo):

    tipo = tipo.upper()

    if nome == "alerta_acucares_adicionados":
        return "Boolean", "bool"

    if "INT" in tipo:
        return "Integer", "int"

    if any(t in tipo for t in [
        "FLOAT", "REAL", "DOUBLE", "NUMERIC"
    ]):
        return "Float", "float"

    if "VARCHAR" in tipo:
        return "String", "str"

    return "Text", "str"

modelo = [
    "from sqlalchemy import Column, Integer, String, Float, Text, Boolean",
    "from app.database import Base",
    "",
    "",
    "class Produto(Base):",
    "",
    '    __tablename__ = "produtos"',
    ""
]

schema = [
    "from pydantic import BaseModel, ConfigDict",
    "from typing import Optional",
    "",
    "",
    "class ProdutoResponse(BaseModel):",
    ""
]

for campo in campos:

    _, nome, tipo, obrigatorio, _, chave = campo

    if not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*",
        nome
    ):
        raise ValueError(nome)

    tipo_sql, tipo_python = tipos(nome, tipo)

    if nome == "id":

        modelo.append(
            "    id = Column(Integer, primary_key=True, index=True)"
        )

        schema.append("    id: int")

    elif nome == "codigo_barras":

        modelo.append(
            "    codigo_barras = Column(String, unique=True, nullable=False, index=True)"
        )

        schema.append("    codigo_barras: str")

    else:

        modelo.append(
            f"    {nome} = Column({tipo_sql})"
        )

        schema.append(
            f"    {nome}: Optional[{tipo_python}] = None"
        )

schema.extend([
    "",
    "    model_config = ConfigDict(from_attributes=True)",
    ""
])

codigo_modelo = "\n".join(modelo) + "\n"

codigo_schema = "\n".join(schema) + "\n"

compile(codigo_modelo, str(MODELO), "exec")
compile(codigo_schema, str(SCHEMA), "exec")

MODELO.write_text(
    codigo_modelo,
    encoding="utf-8"
)

SCHEMA.write_text(
    codigo_schema,
    encoding="utf-8"
)

print("\n=== ATUALIZACAO DA API ===")
print("Campos no banco:", len(campos))
print("Campos no modelo:", len(campos))
print("Campos no schema:", len(campos))
print("Backup:", BACKUP)
print("\nModelo atualizado:", MODELO.name)
print("Schema atualizado:", SCHEMA.name)
print("\nAtualizacao concluida!")
