import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]

BANCO = Path(os.getenv("BIODESSERT_EVIDENCIAS_DB_PATH") or RAIZ / "data/evidencias_cientificas.db").expanduser().resolve()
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


CAMPOS_ESTUDO = frozenset("""
    id doi fonte titulo autores ano revista referencia amostra respostas_iniciais
    excluidas perguntas periodo metodologia palavras_distintas ocorrencias
    status_validacao observacoes microdados reutilizacao apendices
""".split())
CAMPOS_RESULTADO = frozenset("""
    id id_estudo categoria variavel descricao frequencia_absoluta percentual unidade
    denominador pagina tabela_figura metodo_extracao status_validacao observacoes doi
    fonte frequencia_aproximada incerteza_aproximada
""".split())
CAMPOS_CLASSES = CAMPOS_RESULTADO | {
    "termos_associados", "necessidades", "preferencias", "motivacoes", "implicacoes_produto",
}
logger = logging.getLogger(__name__)


class EvidenciasIndisponiveis(Exception):
    """O pacote científico não pode ser servido."""


def ler_evidencias():
    try:
        with closing(sqlite3.connect(f"{BANCO.as_uri()}?mode=ro", uri=True)) as banco:
            banco.row_factory = sqlite3.Row
            dados = {}
            for tabela in TABELAS:
                campos = (
                    CAMPOS_ESTUDO if tabela == "estudos_cientificos"
                    else CAMPOS_CLASSES if tabela == "classes_tematicas"
                    else CAMPOS_RESULTADO
                )
                consulta = banco.execute(f'SELECT * FROM "{tabela}" ORDER BY id')
                faltantes = campos.difference(coluna[0] for coluna in consulta.description)
                if faltantes:
                    raise sqlite3.DatabaseError(f"{tabela}: colunas ausentes {sorted(faltantes)}")
                dados[tabela] = [{chave: linha[chave] for chave in linha.keys() if chave in campos}
                                 for linha in consulta]
            return dados
    except (sqlite3.Error, OSError) as erro:
        logger.error("Banco científico indisponível em %s: %s", BANCO, erro)
        raise EvidenciasIndisponiveis from erro
