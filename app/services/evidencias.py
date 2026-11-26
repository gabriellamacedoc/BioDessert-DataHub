import sqlite3
from contextlib import closing

from app.database import RAIZ

BANCO = RAIZ / "data/evidencias_cientificas.db"
DOI = "10.1016/j.foodres.2025.117874"
FONTE = f"https://doi.org/{DOI}"
SECOES = {
    "demografia": "perfil_demografico",
    "sabores": "preferencias_sabores",
    "ingredientes-funcionais": "ingredientes_funcionais_preferidos",
    "motivacoes": "motivacoes_consumo",
    "barreiras": "barreiras_consumo",
    "classes-tematicas": "classes_tematicas",
    "habitos": "habitos_consumo",
    "limitacoes": "limitacoes_estudos",
    "qualitativas": "evidencias_qualitativas",
}
TABELAS = ("estudos_cientificos", *SECOES.values())


def ler_evidencias():
    with closing(sqlite3.connect(f"{BANCO.as_uri()}?mode=ro", uri=True)) as banco:
        banco.row_factory = sqlite3.Row
        return {
            tabela: [dict(linha) for linha in banco.execute(f'SELECT * FROM "{tabela}" ORDER BY id')]
            for tabela in TABELAS
        }
