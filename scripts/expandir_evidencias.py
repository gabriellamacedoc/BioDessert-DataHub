"""Gera o pacote científico candidato em um diretório novo."""

import argparse
import csv
import json
import math
import shutil
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

from openpyxl import Workbook

from scripts.evidencias_v2 import extracoes
from scripts.snapshots import calcular_sha256

RAIZ = Path(__file__).resolve().parents[1]
CURADORIA = Path(__file__).with_name("evidencias_v2")
ATIVO = RAIZ / "data/evidencias_cientificas.db"
COMERCIAL = RAIZ / "data/processed/curada_v2_1/biodessert_v2_1.db"
SAIDA = RAIZ / "data/processed/evidencias/v2_candidata"
NOME_BANCO = "evidencias_cientificas_v2_candidata.db"


def leitura(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


class Curadoria:
    def __init__(self, banco, estudo):
        self.banco = banco
        self.estudo = estudo
        self.artigo = None

    def fonte(self, codigo, url, tipo, licenca, sha256=None, *, acesso="Texto integral público"):
        self.banco.execute("INSERT INTO fontes_dados VALUES (?,?,?,?,?,?,?)",
                           (self.estudo, codigo, url, tipo, licenca, sha256, acesso))
        if codigo == "artigo":
            self.artigo = url

    def amostra(self, codigo, populacao, unidade, n, origem, *, pais="Brasil"):
        self.banco.execute("INSERT INTO amostras_estudo VALUES (?,?,?,?,?,?,?)",
                           (self.estudo, codigo, pais, populacao, unidade, n, origem))

    def etapa(self, codigo, amostra, metodo, origem):
        self.banco.execute("INSERT INTO etapas_estudo VALUES (?,?,?,?,?)",
                           (self.estudo, codigo, amostra, metodo, origem))

    def escala(self, codigo, minimo, maximo, ancoras):
        self.banco.execute("INSERT INTO escalas_medicao VALUES (?,?,?,?,?)",
                           (self.estudo, codigo, minimo, maximo, ancoras))

    def produto(self, codigo, categoria, descricao, origem):
        self.banco.execute("INSERT INTO produtos_avaliados VALUES (?,?,?,?,?)",
                           (self.estudo, codigo, categoria, descricao, origem))

    def resultado(self, etapa, categoria, variavel, valor, unidade, origem, *,
                  estatistica="média", produto=None, grupo=None, escala=None,
                  denominador=None, status="conferido", nota=None):
        self.banco.execute("""
            INSERT INTO resultados_agregados
            (estudo,etapa,produto,grupo,categoria,variavel,estatistica,valor,
             unidade,escala,denominador,fonte,origem,metodo_extracao,status,nota)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (self.estudo, etapa, produto, grupo, categoria, variavel, estatistica,
              valor, unidade, escala, denominador, self.artigo, origem,
              "Transcrição de valor explícito", status, nota))

    def valores(self, etapa, categoria, origem, unidade, valores, **opcoes):
        for variavel, valor in valores.items():
            self.resultado(etapa, categoria, variavel, valor, unidade, origem, **opcoes)

    def achado(self, etapa, categoria, sintese, origem, status="conferido"):
        self.banco.execute("""
            INSERT INTO achados_qualitativos
            (estudo,etapa,categoria,sintese,fonte,origem,metodo_extracao,status)
            VALUES (?,?,?,?,?,?,?,?)
        """, (self.estudo, etapa, categoria, sintese, self.artigo, origem, "Síntese editorial", status))

    def observacao(self, produto, preco, quantidade, unidade):
        self.banco.execute("""
            INSERT INTO observacoes_comerciais
            (fonte,produto,data_observacao,praca,canal,preco,moeda,quantidade,unidade,origem)
            VALUES (?,?,'2021-04-05','Chapecó/SC','Site do Brasão Supermercados',?,
                    'BRL',?,?,'p. 11, Tabela 2; valores unitários')
        """, (self.artigo, produto, preco, quantidade, unidade))


def carregar(banco):
    banco.executescript((CURADORIA / "esquema.sql").read_text(encoding="utf-8"))
    estudos = {}
    for chave, doi, titulo, autores, ano, revista, url, n, metodo in extracoes.ESTUDOS:
        cursor = banco.execute("""
            INSERT INTO estudos_cientificos
            (doi,fonte,titulo,autores,ano,revista,amostra,metodologia,status_validacao,microdados)
            VALUES (?,?,?,?,?,?,?,?,'Texto integral conferido','Arquivo de microdados não localizado')
        """, (doi, url, titulo, autores, ano, revista, n, metodo))
        estudos[chave] = cursor.lastrowid
        getattr(extracoes, chave)(Curadoria(banco, cursor.lastrowid))
    for codigo, arquivo, sha in extracoes.FONTES_POF:
        banco.execute("INSERT INTO fontes_dados VALUES (NULL,?,?,?,?,?,?)",
                      ("pof-" + codigo, extracoes.IBGE + arquivo, "Arquivo oficial POF 2017–2018",
                       "Acesso público IBGE; citar edição e arquivo", sha,
                       "Inspecionado" if sha else "Localizado no índice oficial"))
    cur = banco.execute("""
        INSERT INTO hipoteses_pesquisa (enunciado,populacao_alvo,status)
        VALUES ('Testar interação entre redução de açúcar e cremosidade no agrado de mousses lácteas.',
                'Consumidores brasileiros de sobremesas lácteas','a testar')
    """)
    for chave, motivo in (("cutrim", "A consistência teve avaliações distintas entre produtos."),
                          ("gregorio", "As formulações de mousse diferem em textura e aceitação.")):
        banco.execute("INSERT INTO hipoteses_fontes VALUES (?,?,?)",
                      (cur.lastrowid, estudos[chave], motivo))
    return estudos


def inventario(db):
    return {nome: db.execute(f'SELECT count(*) FROM "{nome}"').fetchone()[0]
            for nome, in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}


def validar(db, origem):
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("Falha de integridade SQLite")
    if db.execute("PRAGMA foreign_key_check").fetchall():
        raise ValueError("Falha de chave estrangeira")
    for tabela in inventario(origem):
        campos = origem.execute(f'PRAGMA table_info("{tabela}")').fetchall()
        if db.execute(f'PRAGMA table_info("{tabela}")').fetchall() != campos:
            raise ValueError(f"Esquema herdado alterado em {tabela}")
        herdados = origem.execute(f'SELECT * FROM "{tabela}" ORDER BY id').fetchall()
        if tabela == "estudos_cientificos":
            atuais = [db.execute("SELECT * FROM estudos_cientificos WHERE id=?", (linha[0],)).fetchone()
                      for linha in herdados]
        else:
            atuais = db.execute(f'SELECT * FROM "{tabela}" ORDER BY id').fetchall()
        if herdados != atuais:
            raise ValueError(f"Registros herdados alterados em {tabela}")
    for origem_linha, estatistica, valor, unidade, minimo, maximo, denominador, n_amostra in db.execute("""
        SELECT origem,estatistica,valor,unidade,minimo,maximo,denominador,n_amostra
        FROM evidencias_extraidas
    """):
        if not origem_linha.strip() or not math.isfinite(valor):
            raise ValueError(f"Origem ou valor inválido em {origem_linha}")
        if estatistica == "média" and unidade == "pontos" and (
            minimo is None or not minimo <= valor <= maximo
        ):
            raise ValueError(f"Média fora da escala em {origem_linha}")
        if estatistica == "contagem" and (valor < 0 or not valor.is_integer() or
                                           denominador is not None and valor > denominador):
            raise ValueError(f"Contagem incompatível em {origem_linha}")
        if denominador is not None and n_amostra is not None and denominador > n_amostra:
            raise ValueError(f"Denominador maior que a amostra em {origem_linha}")


def csv_resultado(destino, cursor):
    with destino.open("w", newline="", encoding="utf-8-sig") as arquivo:
        writer = csv.writer(arquivo)
        writer.writerow([campo[0] for campo in cursor.description])
        writer.writerows(cursor)


def exportar(db, pasta, estudos, *, nome_planilha="evidencias_cientificas_v2_candidata.xlsx", visoes=()):
    pasta_csv = pasta / "csv"
    pasta_csv.mkdir()
    for chave, id_estudo in estudos.items():
        for tabela in ("fontes_dados", "amostras_estudo", "etapas_estudo", "produtos_avaliados", "escalas_medicao"):
            csv_resultado(pasta_csv / f"{chave}_{tabela}.csv",
                          db.execute(f"SELECT * FROM {tabela} WHERE estudo=? ORDER BY codigo", (id_estudo,)))
        csv_resultado(pasta_csv / f"{chave}_estudo.csv",
                      db.execute("SELECT * FROM estudos_cientificos WHERE id=?", (id_estudo,)))
        for sufixo, sql in (
            ("resultados", "SELECT * FROM evidencias_extraidas WHERE estudo=? ORDER BY id"),
            ("qualitativos", "SELECT * FROM achados_qualitativos WHERE estudo=? ORDER BY id"),
            ("observacoes_comerciais", """SELECT o.* FROM observacoes_comerciais o
                 JOIN fontes_dados f ON o.fonte=f.url WHERE f.estudo=? ORDER BY o.id"""),
        ):
            csv_resultado(pasta_csv / f"{chave}_{sufixo}.csv", db.execute(sql, (id_estudo,)))
    livro = Workbook(write_only=True)
    for tabela in (*inventario(db), "evidencias_extraidas", *visoes):
        aba = livro.create_sheet("ingredientes_preferidos" if tabela == "ingredientes_funcionais_preferidos" else tabela)
        cursor = db.execute(f'SELECT * FROM "{tabela}" ORDER BY rowid' if tabela == "estudos_cientificos"
                            else f'SELECT * FROM "{tabela}"')
        aba.append([campo[0] for campo in cursor.description])
        for linha in cursor:
            aba.append(linha)
    mapa = livro.create_sheet("mapa_pof")
    with (pasta / "mapa_pof.csv").open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.reader(arquivo):
            mapa.append(linha)
    livro.save(pasta / nome_planilha)


def json_salvar(pasta, nome, dados):
    (pasta / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def montar(saida=SAIDA, *, ativo=ATIVO):
    saida = saida.resolve()
    if saida.exists():
        raise FileExistsError(f"Use um diretório de saída novo: {saida}")
    antes = calcular_sha256(ativo)
    comercial = calcular_sha256(COMERCIAL)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".evidencias-", dir=saida.parent) as temporario:
        pasta = Path(temporario) / saida.name
        pasta.mkdir()
        db_path = pasta / NOME_BANCO
        with closing(leitura(ativo)) as origem, closing(sqlite3.connect(db_path)) as db:
            origem.backup(db)
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                estudos = carregar(db)
                validar(db, origem)
            shutil.copyfile(CURADORIA / "mapa_pof.csv", pasta / "mapa_pof.csv")
            for nome in ("dicionario-evidencias-v2.md", "extracao-evidencias-v2.md"):
                shutil.copyfile(RAIZ / "docs" / nome, pasta / nome)
            exportar(db, pasta, estudos)
            originais, candidata = inventario(origem), inventario(db)
            comparacao = {"original": originais, "candidata": candidata,
                          "registros_originais_preservados": sum(originais.values()),
                          "linhas_novas_total": sum(candidata.values()) - sum(originais.values())}
            json_salvar(pasta, "comparacao.json", comparacao)
            indicadores = {}
            for chave, id_estudo in estudos.items():
                indicadores[chave] = {
                    tabela: dict(db.execute(f"SELECT categoria,count(*) FROM {tabela} WHERE estudo=? GROUP BY categoria", (id_estudo,)))
                    for tabela in ("resultados_agregados", "achados_qualitativos")
                }
                indicadores[chave]["observacoes_comerciais"] = db.execute("""
                    SELECT count(*) FROM observacoes_comerciais o JOIN fontes_dados f ON f.url=o.fonte
                    WHERE f.estudo=?""", (id_estudo,)).fetchone()[0]
            qualidade = dict(zip(("total", "com_fonte", "com_origem", "com_metodo", "com_escala",
                                  "com_denominador", "conflitantes", "aproximados"),
                                 db.execute("""SELECT count(*),count(fonte),count(origem),count(metodo_extracao),
                                              count(escala),count(denominador),sum(status='conflitante'),
                                              sum(status='aproximado') FROM resultados_agregados""").fetchone(), strict=True))
            with (pasta / "mapa_pof.csv").open(encoding="utf-8") as arq:
                pof = Counter(f"{r['modulo']} / {r['estado']}" for r in csv.DictReader(arq))
            json_salvar(pasta, "qualidade.json", {"resultados": qualidade, "por_estudo": indicadores,
                        "mapa_pof": pof, "integridade": "ok", "violacoes_fk": 0,
                        "respostas_individuais_importadas": 0})
            fontes = [dict(zip(("estudo","codigo","url","tipo","licenca","sha256","acesso"), r, strict=True))
                      for r in db.execute("SELECT * FROM fontes_dados ORDER BY estudo,codigo")]
        if calcular_sha256(ativo) != antes or calcular_sha256(COMERCIAL) != comercial:
            raise RuntimeError("Um banco de referência mudou durante a geração")
        json_salvar(pasta, "manifesto.json", {"versao": "2 candidata", "ativada": False,
                    "estudos_adicionados": estudos, "sha256_cientifico_ativo": antes,
                    "sha256_comercial_v2_1": comercial, "fontes": fontes,
                    "arquivos_sha256": {p.relative_to(pasta).as_posix(): calcular_sha256(p)
                                        for p in sorted(pasta.rglob("*")) if p.is_file()}})
        pasta.rename(saida)
    return saida


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=SAIDA)
    print(montar(parser.parse_args().saida))
