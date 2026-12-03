"""Leitura local do acervo validado. Esta camada não cria nem migra bancos."""
import csv
import logging
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from fastapi import HTTPException

PASTA = Path(__file__).resolve().parents[2] / "data" / "kowalska"
BANCO = PASTA / "kowalska.sqlite3"
DICIONARIO = PASTA / "dicionario_de_dados.csv"
DOI = "10.32383/appdr/196513"
REFERENCIA = (
    "Kowalska MK, Sołtysiak H, Feszterova M, Turek P, Zbikowska A. "
    "Evaluation of a New Dairy Product with Potential Functional Properties. "
    f"Acta Poloniae Pharmaceutica – Drug Research. 2024;81(5):793–811. DOI {DOI}."
)
TABELAS = (
    "fonte", "componente_estudo", "variavel", "categoria", "origem", "base_agregacao",
    "base_estrato", "resultado_agregado", "teste_associacao", "auxiliar",
    "observacao_auditoria", "referencia_externa",
)
CONTAGENS = {"resultado_agregado": 273, "teste_associacao": 33, "auxiliar": 43, "variavel": 24}
log = logging.getLogger(__name__)


def indisponivel(erro):
    log.warning("Acervo Kowalska indisponível: %s", erro)
    return HTTPException(503, "Acervo local de Kowalska indisponível ou incompatível.")


@contextmanager
def conectar():
    try:
        uri = BANCO.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            fontes = db.execute("SELECT id FROM fonte").fetchall()
            if [linha[0] for linha in fontes] != [DOI]:
                raise sqlite3.DatabaseError("DOI incompatível com a fonte Kowalska.")
            yield db
    except (sqlite3.Error, OSError, UnicodeError, csv.Error) as erro:
        raise indisponivel(erro) from erro


def ler():
    with conectar() as db:
        acervo = {tabela: [dict(linha) for linha in db.execute(f'SELECT * FROM "{tabela}" ORDER BY rowid')]
                  for tabela in TABELAS}
        if any(len(acervo[tabela]) != total for tabela, total in CONTAGENS.items()):
            raise indisponivel("Contagens diferentes das do acervo validado.")
        return acervo


def ler_dicionario(db):
    with DICIONARIO.open(encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    esquema = {(tabela, coluna[1], coluna[2]) for tabela in TABELAS
               for coluna in db.execute(f'PRAGMA table_info("{tabela}")')}
    chaves = {(r.get("tabela"), r.get("campo"), r.get("tipo_dado")) for r in linhas}
    metadados = {"tabela", "campo", "tipo_dado", "nome_pt", "nome_original", "descricao",
                 "unidade_medida", "valores_permitidos", "denominador", "fonte",
                 "localizacao_artigo", "estado_validacao", "limitacoes"}
    if (len(linhas) != 106 or chaves != esquema or
            any(set(r) != metadados or any(not valor for valor in r.values()) for r in linhas)):
        raise sqlite3.DatabaseError("Dicionário local inconsistente com o esquema da base.")
    return linhas
