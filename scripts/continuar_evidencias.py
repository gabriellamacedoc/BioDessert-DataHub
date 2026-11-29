"""Amplia a candidata científica v2 com estudos e estimativas POF auditáveis."""

import argparse
import csv
import json
import shutil
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

from scripts.evidencias_v2.extracoes import IBGE
from scripts.evidencias_v3 import extracoes, pof
from scripts.expandir_evidencias import (
    ATIVO, COMERCIAL, RAIZ, SAIDA as ANTERIOR, NOME_BANCO as BANCO_ANTERIOR,
    Curadoria, exportar, inventario, json_salvar, leitura, validar,
)
from scripts.snapshots import calcular_sha256

SAIDA = ANTERIOR.with_name("v3_candidata")
BANCO = "evidencias_cientificas_v3_candidata.db"
DATAVERSE = "https://uek.rodbuk.pl/dataset.xhtml?persistentId=doi:10.58116/UEK/PUBLZH"
TABELA_POF = "https://www.ibge.gov.br/biblioteca/visualizacao/livros/liv101742.pdf"


def preservar(db, anterior):
    for tabela, in anterior.execute("SELECT name FROM sqlite_master WHERE type='table'"):
        colunas = anterior.execute(f'PRAGMA table_info("{tabela}")').fetchall()
        if db.execute(f'PRAGMA table_info("{tabela}")').fetchall() != colunas:
            raise ValueError(f"Esquema anterior alterado: {tabela}")
        original = set(anterior.execute(f'SELECT * FROM "{tabela}"'))
        if not original.issubset(set(db.execute(f'SELECT * FROM "{tabela}"'))):
            raise ValueError(f"Registros anteriores alterados: {tabela}")


def ler_manifesto(pasta):
    manifesto = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    for caminho, sha in manifesto["arquivos_sha256"].items():
        if calcular_sha256(pasta / caminho) != sha:
            raise ValueError(f"Arquivo anterior divergente: {caminho}")
    return manifesto


def carregar_estudos(db):
    estudos = {}
    for chave,doi,titulo,autores,ano,revista,url,n,licenca in extracoes.ESTUDOS:
        parcial = chave in ("crown","freire2024")
        c = db.execute("""INSERT INTO estudos_cientificos
            (doi,fonte,titulo,autores,ano,revista,amostra,status_validacao,reutilizacao,microdados)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (doi,url,titulo,autores,ano,revista,n,"Extração parcial" if parcial else "Texto integral consultado",
             licenca,"sem arquivo público verificado" if chave!="freire2024" else "Dados não compartilhados segundo o artigo"))
        estudos[chave] = c.lastrowid
        curadoria = Curadoria(db,c.lastrowid)
        curadoria.fonte("artigo",url,"Trechos de texto e tabelas" if chave=="crown" else "Resumo e metadados" if parcial else "Artigo",
                        licenca,extracoes.HASHES.get(chave),acesso="Consulta parcial" if parcial else "Texto integral público")
        getattr(extracoes,chave)(curadoria)
    return estudos


def carregar_pof(db, analise):
    db.executescript("""
    CREATE TABLE estimativas_pof (
        modulo TEXT NOT NULL,
        dominio TEXT NOT NULL,
        medida TEXT NOT NULL,
        unidade TEXT NOT NULL,
        estimativa REAL,
        erro_padrao REAL CHECK(erro_padrao>=0),
        cv_percentual REAL CHECK(cv_percentual>=0),
        n_elegivel INTEGER NOT NULL CHECK(n_elegivel>0),
        n_positivo INTEGER NOT NULL CHECK(n_positivo BETWEEN 0 AND n_elegivel),
        status TEXT NOT NULL,
        fonte TEXT NOT NULL REFERENCES fontes_dados(url),
        CHECK((estimativa IS NULL AND erro_padrao IS NULL AND cv_percentual IS NULL)
          OR (estimativa IS NOT NULL AND erro_padrao IS NOT NULL AND cv_percentual IS NOT NULL)),
        PRIMARY KEY(modulo,dominio,medida)
    ) WITHOUT ROWID;
    """)
    for modulo in ("consumo","aquisicao_caderneta"):
        for r in analise[modulo]:
            db.execute("INSERT INTO estimativas_pof VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
                modulo,r["dominio"],r["medida"],r["unidade"],r["estimativa"],r["erro_padrao"],
                r["cv_percentual"],r["n_elegivel"],r["n_positivo"],r["status"],IBGE+"Dados_20230713.zip",
            ))


def planilha_csv(arquivo, linhas):
    with arquivo.open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(linhas[0]))
        writer.writeheader()
        writer.writerows(linhas)


def revisar_conflitos(db):
    decisoes = {
        2: ("Métodos e Tabela 5 do PDF SciELO", "Escala de compra e dicotomização têm direções incompatíveis. A tabela informa razão de chances. Mantida a transcrição."),
        3: ("p. 143–145, PDF da HU Revista", "Resumo e métodos indicam 7 pontos, enquanto o parágrafo dos resultados TD diz 9. Não há dados originais para decidir."),
        4: ("Figuras 5 e Tabelas 1–2 do artigo", "Mantidas as duas periodicidades e os custos publicados. A gelatina por receita permanece irreconciliável com a embalagem e quantidade do artigo."),
        5: ("p. 629, §3.1 no PDF SciELO", "71% e 39% aparecem na publicação; a sobreposição de papéis não é esclarecida."),
    }
    db.row_factory = sqlite3.Row
    try:
        linhas = [dict(r) for r in db.execute("""SELECT id,estudo,etapa,variavel,estatistica,valor,
                        unidade,origem,fonte FROM resultados_agregados WHERE status='conflitante'
                        AND estudo IN (2,3,4,5) ORDER BY id""")]
    finally:
        db.row_factory = None
    for r in linhas:
        r["fonte_revisao"],r["decisao"] = decisoes[r["estudo"]]
    return linhas


def qualidade(db):
    return dict(zip(("total","com_escala","com_denominador","media_em_pontos_sem_escala",
                     "percentuais_sem_denominador","conflitantes"),
                    db.execute("""SELECT count(*),count(escala),count(denominador),
                       sum(estatistica='média' AND unidade='pontos' AND escala IS NULL),
                       sum(unidade='%' AND denominador IS NULL),sum(status='conflitante')
                       FROM resultados_agregados""").fetchone(), strict=True))


def montar(arquivo_pof, saida=SAIDA, *, anterior=ANTERIOR):
    saida=saida.resolve()
    if saida.exists():
        raise FileExistsError(f"Use um diretório novo: {saida}")
    manifesto_anterior = ler_manifesto(anterior)
    referencias = {p:calcular_sha256(p) for p in (ATIVO,COMERCIAL,anterior/BANCO_ANTERIOR,arquivo_pof)}
    mapa = pof.revisar(anterior/"mapa_pof.csv")
    analise = pof.analisar(arquivo_pof,mapa)
    saida.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".evidencias-v3-",dir=saida.parent) as temp:
        pasta = Path(temp)/saida.name
        pasta.mkdir()
        db_path = pasta/BANCO
        with closing(leitura(anterior/BANCO_ANTERIOR)) as origem, closing(sqlite3.connect(db_path)) as db:
            origem.backup(db)
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                estudos = carregar_estudos(db)
                db.execute("INSERT INTO fontes_dados VALUES (NULL,?,?,?,?,?,?)",
                           ("dataverse-jogurty",DATAVERSE,"Catálogo de microdados v1","CC BY-NC-ND 4.0",None,"Catalogado; sem transformação ou importação"))
                carregar_pof(db,analise)
                with closing(leitura(ATIVO)) as ativo:
                    validar(db,ativo)
                preservar(db,origem)
            planilha_csv(pasta/"mapa_pof.csv",mapa)
            planilha_csv(pasta/"pof_consumo.csv",analise["consumo"])
            planilha_csv(pasta/"pof_caderneta.csv",analise["aquisicao_caderneta"])
            conflitos = revisar_conflitos(db)
            planilha_csv(pasta/"revisao_conflitos_v2.csv",conflitos)
            exportar(db,pasta,manifesto_anterior["estudos_adicionados"] | estudos)
            planilha_csv(pasta/"csv"/"pof_estimativas.csv", [
                {"modulo":modulo, **r, "fonte":IBGE+"Dados_20230713.zip"}
                for modulo in ("consumo","aquisicao_caderneta") for r in analise[modulo]
            ])
            novo, antigo = inventario(db),inventario(origem)
            json_salvar(pasta,"comparacao.json",{"v2":antigo,"v3":novo,"v2_total":sum(antigo.values()),
                         "v3_total":sum(novo.values()),"novas_linhas":sum(novo.values())-sum(antigo.values())})
            por_estudo = {chave: {
                tabela:dict(db.execute(f"SELECT categoria,count(*) FROM {tabela} WHERE estudo=? GROUP BY categoria",(id_estudo,)))
                for tabela in ("resultados_agregados","achados_qualitativos")
            } for chave,id_estudo in estudos.items()}
            json_salvar(pasta,"qualidade.json",{"resultados_agregados":qualidade(db),"por_estudo":por_estudo,
                "conflitos_v2_revisados":len(conflitos),"novos_microdados_individuais":0,
                "mapa_pof":dict(Counter(r["recorte"] for r in mapa)),"integridade":"ok","violacoes_fk":0})
            fontes = [dict(zip(("estudo","codigo","url","tipo","licenca","sha256","acesso"),r,strict=True))
                      for r in db.execute("SELECT * FROM fontes_dados ORDER BY estudo,codigo")]
        json_salvar(pasta,"pof_relatorio.json",analise | {"referencia_oficial":TABELA_POF,"bytes_zip":arquivo_pof.stat().st_size,
                    "sha256_zip":referencias[arquivo_pof]})
        shutil.copyfile(RAIZ/"docs/expansao-evidencias-v3.md",pasta/"expansao-evidencias-v3.md")
        shutil.copyfile(RAIZ/"docs/dicionario-evidencias-v2.md",pasta/"dicionario-evidencias-v2.md")
        if any(calcular_sha256(p)!=sha for p,sha in referencias.items()):
            raise RuntimeError("Arquivo de referência mudou durante a geração")
        json_salvar(pasta,"manifesto.json",{"versao":"3 candidata","ativada":False,"estudos_adicionados":estudos,
            "referencias_sha256":{p.name:sha for p,sha in referencias.items()},"fontes":fontes,
            "arquivos_sha256":{p.relative_to(pasta).as_posix():calcular_sha256(p)
                              for p in sorted(pasta.rglob("*")) if p.is_file()}})
        pasta.rename(saida)
    return saida


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pof", type=Path, required=True, help="Arquivo oficial Dados_20230713.zip")
    parser.add_argument("--saida", type=Path, default=SAIDA)
    args = parser.parse_args()
    print(montar(args.pof,args.saida))
