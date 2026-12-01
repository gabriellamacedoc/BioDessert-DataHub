"""Consultas de aquisição e estimativas pontuais da POF 2024–2025."""
import logging
import os
import sqlite3
from contextlib import closing, contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[2]
POF = ROOT / "data/pof_2024_2025"
FONTE = ("https://ftp.ibge.gov.br/Orcamentos_Familiares/"
         "Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/")
UFS = {
    "Norte": dict(zip(("11","12","13","14","15","16","17"), ("RO","AC","AM","RR","PA","AP","TO"))),
    "Nordeste": dict(zip(("21","22","23","24","25","26","27","28","29"), ("MA","PI","CE","RN","PB","PE","AL","SE","BA"))),
    "Sudeste": dict(zip(("31","32","33","35"), ("MG","ES","RJ","SP"))),
    "Sul": dict(zip(("41","42","43"), ("PR","SC","RS"))),
    "Centro-Oeste": dict(zip(("50","51","52","53"), ("MS","MT","GO","DF"))),
}
FAIXAS = (
    ("ate_2000", "Até R$ 2.000", 200_000),
    ("2000_4000", "Mais de R$ 2.000 até R$ 4.000", 400_000),
    ("4000_8000", "Mais de R$ 4.000 até R$ 8.000", 800_000),
    ("8000_16000", "Mais de R$ 8.000 até R$ 16.000", 1_600_000),
    ("mais_16000", "Mais de R$ 16.000", None),
    ("ausente", "Renda ausente", None),
)
REGIAO = "CASE " + " ".join(f"WHEN substr(uf,1,1)='{n}' THEN '{nome}'" for n, nome in enumerate(UFS, 1)) + " END"
RENDA = ("CASE WHEN renda_centavos IS NULL THEN 'ausente' " +
         " ".join(f"WHEN renda_centavos <= {limite} THEN '{codigo}'"
                  for codigo, _, limite in FAIXAS if limite is not None) + " ELSE 'mais_16000' END")
CHAVE = "cod_upa, num_dom, num_uc"
CategoriaConservadora = Literal[
    "Iogurtes (inclui petit suisse conforme cadastro)", "Leites fermentados", "Bebidas lácteas",
    "Coalhadas", "Cremes de leite e natas", "Doce de leite",
]
Categoria = Literal[
    CategoriaConservadora, "Pudins (base láctea não confirmada para todo código)",
    "Sobremesas genéricas (base não especificada)",
]
logger = logging.getLogger(__name__)
ESQUEMA = ("aquisicoes", "classificacao_incerta", "domicilios", "unidades_consumo",
           "moradores", "produtos", "formas_aquisicao")
METODO = {
    "unidade": "registro de aquisição ou despesa",
    "contagens": "Linhas e unidades de consumo observadas na amostra, sem ponderação.",
    "despesa": "V8000_DEFLA × FATOR_ANUALIZACAO ÷ 12 × PESO_FINAL. Inclui valor de aquisições não monetárias quando a forma não é filtrada. A média mensal divide a soma ponderada pelo peso de todas as UCs do domínio de UF, região, situação e renda, inclusive as sem registros selecionados.",
    "formas": "1–6: aquisições monetárias; 7–11: não monetárias; 12: outra, sem classificação monetária. Valores de itens não monetários não representam desembolso.",
    "limites": "Estimativas pontuais do recorte analítico, sem intervalos de confiança. Uma UC é uma unidade amostral, não um consumidor individual. As linhas medem aquisições e despesas. A divulgação não traz ingestão individual, quantidade física ou estabelecimento.",
    "renda": "Faixas analíticas de renda bruta mensal da unidade de consumo, em reais.",
}


@lru_cache(maxsize=1)
def assinatura_esquema():
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript((ROOT / "scripts/pof.sql").read_text())
        return {tabela: detalhes_tabela(db, tabela) for tabela in ESQUEMA}


def detalhes_tabela(db, tabela):
    return tuple(tuple(db.execute(f"PRAGMA {pragma}({tabela})"))
                 for pragma in ("table_info", "foreign_key_list", "index_list"))


@lru_cache(maxsize=8)
def conferir_banco(uri, assinatura):
    # A base tratada é substituída atomicamente. Mudanças de arquivo invalidam a conferência.
    with closing(sqlite3.connect(uri, uri=True)) as db:
        if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise sqlite3.DatabaseError("Falha na verificação de integridade.")
        tabelas = {nome for nome, in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
        if not set(ESQUEMA) <= tabelas:
            raise sqlite3.DatabaseError("Tabelas obrigatórias ausentes.")
        for tabela, detalhes in assinatura_esquema().items():
            if detalhes_tabela(db, tabela) != detalhes:
                raise sqlite3.DatabaseError(f"Esquema inválido: {tabela}.")
        if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise sqlite3.DatabaseError("Falha de integridade referencial.")


@contextmanager
def conectar():
    caminho = Path(os.getenv("BIODESSERT_POF_DB_PATH") or POF / "tratados/pof.sqlite3").expanduser().resolve()
    try:
        info = caminho.stat()
        uri = caminho.as_uri() + "?mode=ro"
        conferir_banco(uri, (info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns))
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.row_factory = sqlite3.Row
            yield db
    except (OSError, sqlite3.Error) as erro:
        logger.warning("Base POF indisponível: %s", erro)
        raise HTTPException(503, "Base POF indisponível ou inválida.") from erro


def linhas(db, sql, args=None):
    return [dict(r) for r in db.execute(sql, args or {})]


def escopo(filtros, tabela="aquisicoes"):
    args = {k: v for k, v in filtros.items() if v is not None}
    dominio = " AND ".join(f"{k}=:{k}" for k in ("uf", "regiao", "situacao", "faixa") if k in args)
    selecao = " AND ".join(f"{coluna}=:{k}" for k, coluna in (
        ("categoria", "p.categoria"), ("forma", "a.v9002"), ("modulo", "a.modulo")
    ) if k in args)
    sql = f"""
        WITH base AS (
            SELECT u.*, d.uf, d.situacao, d.peso_final, {REGIAO} AS regiao, {RENDA} AS faixa
            FROM unidades_consumo u JOIN domicilios d USING (cod_upa, num_dom)
        ), dominio AS (
            SELECT * FROM base WHERE {dominio or '1'}
        ), selecionadas AS (
            SELECT a.*, u.uf, u.situacao, u.regiao, u.faixa, u.peso_final,
                   p.descricao AS produto, p.categoria, p.contexto,
                   a.valor_deflacionado_centavos / 100.0 * a.fator_anualizacao / 12 AS valor_mensal
            FROM {tabela} a JOIN dominio u USING ({CHAVE})
            JOIN produtos p USING (v9001)
            WHERE {selecao or '1'}
        )
    """
    return sql, args


def aquisicoes(db, filtros, limite, offset, incertas):
    sql, args = escopo(filtros, "classificacao_incerta" if incertas else "aquisicoes")
    total = db.execute(sql + " SELECT count(*) FROM selecionadas", args).fetchone()[0]
    return {"total": total, "limite": limite, "offset": offset, "metodologia": METODO, "dados": linhas(db, sql + """
        SELECT id, modulo, v9001, produto, categoria, contexto, uf, regiao, situacao, faixa, v9002,
               f.descricao AS forma, valor_corrente_centavos / 100.0 AS valor_corrente,
               valor_deflacionado_centavos / 100.0 AS valor_deflacionado,
               estado_valor_corrente, imputado
        FROM selecionadas JOIN formas_aquisicao f ON f.codigo=v9002
        ORDER BY id LIMIT :limite OFFSET :offset
    """, {**args, "limite": limite, "offset": offset})}


DIMENSOES = {
    "categorias": ("categoria", None),
    "despesas": ("categoria", None),
    "geografia": ("uf", "uf"),
    "comparacoes-regionais": ("regiao", "regiao"),
    "faixas-renda": ("faixa", "faixa"),
    "formas-aquisicao": ("v9002", None),
    "situacao-domiciliar": ("situacao", "situacao"),
    "indicadores": ("'Total'", None),
}


def agrupar(db, filtros, indicador):
    sql, args = escopo(filtros)
    grupo, dominio = DIMENSOES[indicador]
    por_dominio = dominio or "'Total'"
    juncao = "d.grupo=m.grupo" if dominio else "1"
    return linhas(db, sql + f"""
        , por_uc AS (
            SELECT {grupo} AS grupo, {CHAVE}, peso_final,
                   count(*) AS registros, sum(valor_mensal) AS mensal
            FROM selecionadas GROUP BY 1, {CHAVE}
        ), medidas AS (
            SELECT grupo, sum(registros) AS registros_amostrais, count(*) AS ucs_com_registro,
                   sum(mensal*peso_final) AS despesa
            FROM por_uc GROUP BY grupo
        ), denominadores AS (
            SELECT {por_dominio} AS grupo, count(*) AS ucs_amostrais_dominio,
                   sum(peso_final) AS peso_dominio
            FROM dominio GROUP BY 1
        )
        SELECT m.grupo, m.registros_amostrais, m.ucs_com_registro, d.ucs_amostrais_dominio,
               round(m.despesa,2) AS despesa_mensal_expandida_rs,
               round(m.despesa / d.peso_dominio,2) AS despesa_media_mensal_por_uc_rs
        FROM medidas m JOIN denominadores d ON {juncao}
        ORDER BY m.registros_amostrais DESC, m.grupo
    """, args)


def perfil(db, filtros):
    sql, args = escopo(filtros)
    return linhas(db, sql + f"""
        , alvo AS (SELECT DISTINCT {CHAVE} FROM selecionadas),
          composicao AS (
            SELECT {CHAVE}, count(*) AS moradores,
                   sum(CASE WHEN idade < 18 THEN 1 ELSE 0 END) AS menores_identificados
            FROM alvo JOIN moradores USING ({CHAVE}) GROUP BY {CHAVE}
        )
        SELECT count(*) AS unidades_com_registro, sum(moradores) AS moradores_vinculados_as_ucs,
               round(avg(moradores),2) AS media_amostral_moradores_por_uc,
               round(avg(renda_centavos)/100.0,2) AS media_amostral_renda_mensal_uc_rs,
               count(renda_centavos) AS ucs_com_renda_disponivel,
               sum(CASE WHEN menores_identificados > 0 THEN 1 ELSE 0 END) AS ucs_com_menores_identificados
        FROM composicao JOIN dominio USING ({CHAVE})
    """, args)[0]


def opcoes(db):
    return {
        "categorias": [row[0] for row in db.execute("SELECT DISTINCT categoria FROM produtos WHERE recorte='conservador' ORDER BY categoria")],
        "regioes": UFS, "faixas": [{"codigo": c, "descricao": d} for c, d, _ in FAIXAS],
        "situacoes": {"1": "Urbana", "2": "Rural"},
        "formas": linhas(db, "SELECT * FROM formas_aquisicao ORDER BY codigo"),
        "modulos": {"CADERNETA_COLETIVA": "Caderneta coletiva", "DESPESA_INDIVIDUAL": "Despesa individual"},
    }
