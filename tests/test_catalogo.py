import csv
import json
import sqlite3
import unittest
from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.amazon import repositorio as repositorio_amazon
from app.catalogo.servico import agregar_tabela
from app.catalogo.modelos import Base, Variavel
from app.catalogo import pof as catalogo_pof
from app.fcq import repositorio as repositorio_fcq
from app.kowalska import repositorio
from app.main import criar_app
from app.services import evidencias, pof
from scripts.exportar_catalogo import CatalogoIncompletoError, exportar
from test_api import requisitar


class TesteCatalogo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        status, cls.catalogo = requisitar("/dicionario")
        if status != 200:
            raise AssertionError(f"Catálogo local indisponível: HTTP {status}")
        cls.campos = {
            (v["base"], v["tabela"], v["nome_tecnico"]): v for v in cls.catalogo["variaveis"]
        }

    def test_totais_esquema_e_contagens_dos_bancos(self):
        resumo = self.catalogo["resumo"]
        self.assertEqual((resumo["tabelas"], resumo["campos"], len(self.campos)), (97, 860, 860))
        self.assertEqual(resumo["por_base"], {"pof": 67, "freire": 188, "kowalska": 106, "fcq": 168, "amazon": 331})
        for propriedade, chave in (("dimensao", "por_dimensao"), ("prioridade", "por_prioridade")):
            self.assertEqual(resumo[chave], Counter(v[propriedade] for v in self.campos.values()))
        self.assertEqual(len(resumo["por_dimensao"]), 15)
        self.assertEqual(len(resumo["por_prioridade"]), 4)

        esperados = set()
        relacoes = Counter()
        for base, conexao in (("pof", pof.conectar()), ("kowalska", repositorio.conectar()), ("fcq", repositorio_fcq.conectar()),
                              ("amazon", repositorio_amazon.conectar()), ("freire", closing(sqlite3.connect(
            evidencias.BANCO.as_uri() + "?mode=ro", uri=True,
        )))):
            with conexao as db:
                tabelas = dict(db.execute(
                    "SELECT name, type FROM sqlite_schema WHERE type IN ('table', 'view') "
                    "AND name NOT LIKE 'sqlite_%'"
                ))
                relacoes.update(tabelas.values())
                tipos_fcq = {(r["relacao"], r["campo"]): r["tipo_dado"]
                             for r in repositorio_fcq.dicionario(db)} if base == "fcq" else {}
                if base == "amazon":
                    tipos_fcq = {(r["relacao"], r["variavel"]): r["tipo_sql"].split()[0]
                                 for r in db.execute("SELECT relacao,variavel,tipo_sql FROM dicionario_dados")}
                    tipos_fcq = {chave: "INTEGER" if tipo == "INT" else tipo for chave, tipo in tipos_fcq.items()}
                totais = {}
                for tabela in tabelas:
                    colunas = {coluna[1]: coluna[2] for coluna in db.execute(f'PRAGMA table_info("{tabela}")')}
                    linhas = db.execute(f'SELECT * FROM "{tabela}"').fetchall()
                    totais[tabela] = len(linhas)
                    for posicao, (campo, tipo) in enumerate(colunas.items()):
                        chave = (base, tabela, campo)
                        esperados.add(chave)
                        com_valor = set()
                        nulos = vazios = zeros = 0
                        for linha in linhas:
                            valor = linha[posicao]
                            if valor is None:
                                nulos += 1
                            elif isinstance(valor, str) and not valor.strip():
                                vazios += 1
                            else:
                                com_valor.add(valor)
                                zeros += valor == 0
                        with self.subTest(base=base, tabela=tabela, campo=campo):
                            ficha = self.campos[chave]
                            self.assertEqual(ficha["tipo"], tipos_fcq.get((tabela, campo), tipo))
                            self.assertEqual(ficha["total"], len(linhas))
                            self.assertEqual(ficha["preenchidos"], len(linhas) - nulos - vazios)
                            self.assertEqual(ficha["ausentes"], nulos + vazios)
                            self.assertEqual(ficha["nulos"], nulos)
                            self.assertEqual(ficha["textos_vazios"], vazios)
                            self.assertEqual(ficha["zeros_numericos"], zeros)
                            self.assertEqual(ficha["distintos"], len(com_valor))
                            self.assertEqual(ficha["percentual_preenchimento"],
                                             round(100 * ficha["preenchidos"] / len(linhas), 2))
                            for metadado in ("nome_amigavel", "descricao", "campo_original",
                                             "finalidade_analitica", "aplicacao_frente_c", "limitacoes"):
                                self.assertTrue(ficha[metadado])
                if base == "pof":
                    self.assertEqual((totais["aquisicoes"], totais["classificacao_incerta"]), (20130, 636))
                elif base == "freire":
                    self.assertEqual(sum(totais.values()), 84)
                elif base == "kowalska":
                    self.assertEqual((totais["resultado_agregado"], totais["teste_associacao"]), (273, 33))
        self.assertEqual(set(self.campos), esperados)
        self.assertEqual(relacoes, {"table": 74, "view": 23})
        self.assertEqual(resumo["tabelas_fisicas"], relacoes["table"])
        self.assertEqual(resumo["visoes"], relacoes["view"])

    def test_ausencia_estrutural_indisponibilidade_e_zero(self):
        subgrupo = self.campos["pof", "produtos", "subgrupo_ibge"]
        self.assertEqual((subgrupo["nulos"], subgrupo["textos_vazios"], subgrupo["distintos"]), (0, 5, 3))
        self.assertEqual(subgrupo["categorias_ausencia"], ["estrutural"])
        mes = self.campos["pof", "aquisicoes", "ultimo_mes"]
        self.assertEqual(mes["categorias_ausencia"], ["estrutural"])
        denominador = self.campos["freire", "preferencias_sabores", "denominador"]
        self.assertEqual(denominador["categorias_ausencia"], ["indisponivel"])
        monetaria = self.campos["pof", "formas_aquisicao", "monetaria"]
        self.assertEqual((monetaria["zeros_numericos"], monetaria["nulos"], monetaria["preenchidos"]),
                         (5, 1, 11))

    def test_tabela_vazia_nao_tem_percentual(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE itens(monetaria INTEGER)")
            campo = catalogo_pof.TABELAS["formas_aquisicao"][-1]
            ficha, = agregar_tabela(db, Base.POF, "itens", (campo,))
        self.assertEqual((ficha.total, ficha.distintos), (0, 0))
        self.assertIsNone(ficha.percentual_preenchimento)
        self.assertEqual(ficha.categorias_ausencia, ())

    def test_filtros_e_swagger(self):
        query = ("base=freire&tabela=preferencias_sabores&dimensao=preferencias_sensoriais"
                 "&prioridade=analitico_prioritario")
        status, resposta = requisitar("/dicionario", query=query)
        self.assertEqual(status, 200)
        self.assertEqual(resposta["resumo"]["tabelas"], 1)
        self.assertEqual(resposta["resumo"]["campos"], 3)
        for filtro in ("base=invalida", "prioridade=alta", "dimensao=outra",
                       "base=pof&base=pof", "extra=1", "tabela="):
            self.assertEqual(requisitar("/dicionario", query=filtro)[0], 422)
        self.assertEqual(requisitar("/dicionario", query="tabela=desconhecida")[1]["variaveis"], [])
        _, swagger = requisitar("/openapi.json")
        contrato = swagger["paths"]["/dicionario"]["get"]
        self.assertEqual({p["name"] for p in contrato["parameters"]},
                         {"base", "tabela", "dimensao", "prioridade"})
        self.assertEqual(contrato["responses"]["200"]["content"]["application/json"]["schema"],
                         {"$ref": "#/components/schemas/RespostaCatalogo"})

    def test_publico_nao_consulta_pof_ou_serve_csv(self):
        app = criar_app("publico")
        with patch.object(pof, "conectar", side_effect=AssertionError("Base POF interna")):
            status, publico = requisitar("/dicionario", aplicacao=app)
            self.assertEqual(status, 200)
            self.assertEqual(publico["resumo"]["por_base"], {"freire": 188})
            self.assertEqual(publico["resumo"]["tabelas"], 10)
            self.assertEqual({v["nivel_acesso"] for v in publico["variaveis"]}, {"agregado_publico"})
            self.assertEqual(publico["variaveis"],
                             [v for v in self.catalogo["variaveis"] if v["base"] == "freire"])
            for query in ("base=pof", "base=kowalska", "tabela=aquisicoes", "dimensao=distribuicao_geografica"):
                status, resposta = requisitar("/dicionario", query=query, aplicacao=app)
                self.assertEqual(status, 200)
                self.assertEqual(resposta["variaveis"], [])
                self.assertEqual(resposta["resumo"]["campos"], 0)
        for rota in ("/data/dicionario_unificado.csv", "/static/dicionario_unificado.csv"):
            self.assertEqual(requisitar(rota, aplicacao=app)[0], 404)

    def test_erro_de_origem_e_independencia_dos_filtros(self):
        with TemporaryDirectory() as pasta:
            ausente = Path(pasta) / "ausente.sqlite3"
            with patch.object(evidencias, "BANCO", ausente):
                self.assertEqual(requisitar("/dicionario", query="base=freire")[0], 503)
                self.assertEqual(requisitar("/dicionario", query="base=pof")[0], 200)
            with patch.dict("os.environ", {"BIODESSERT_POF_DB_PATH": str(ausente)}):
                self.assertEqual(requisitar("/dicionario", query="base=pof")[0], 503)
                self.assertEqual(requisitar("/dicionario", query="base=freire")[0], 200)

    def test_exportacao_csv_reconcilia_com_api(self):
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "catalogo.csv"
            resumo = exportar(caminho)
            self.assertTrue(caminho.read_bytes().startswith(b"\xef\xbb\xbf"))
            with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
                leitor = csv.DictReader(arquivo)
                self.assertEqual(leitor.fieldnames, list(Variavel.model_fields))
                linhas = list(leitor)
            self.assertEqual(resumo.model_dump(mode="json"), self.catalogo["resumo"])
            chaves = [(v["base"], v["tabela"], v["nome_tecnico"]) for v in linhas]
            self.assertEqual(len(linhas), resumo.campos)
            self.assertEqual(len(chaves), len(set(chaves)))
            self.assertEqual(set(chaves), set(self.campos))
            for linha in linhas:
                chave = (linha["base"], linha["tabela"], linha["nome_tecnico"])
                with self.subTest(campo=chave):
                    for coluna, valor in self.campos[chave].items():
                        if coluna == "categorias_ausencia":
                            self.assertEqual(json.loads(linha[coluna]), valor)
                        else:
                            self.assertEqual(linha[coluna], "" if valor is None else str(valor), coluna)
                    if chave[0] in ("fcq", "amazon"):
                        objeto = "Visão" if chave[1].startswith("v_") else "Tabela"
                        self.assertTrue(linha["limitacoes"].startswith(f"{objeto} SQLite."))

    def test_exportacao_incompleta_preserva_arquivo_anterior(self):
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "catalogo.csv"
            anterior = b"catalogo anterior\r\n"
            caminho.write_bytes(anterior)
            for fonte in (repositorio, repositorio_fcq):
                with self.subTest(fonte=fonte.__name__), patch.object(
                    fonte, "DICIONARIO", Path(pasta) / "ausente.csv",
                ):
                    with self.assertRaisesRegex(CatalogoIncompletoError, "Fontes ausentes"):
                        exportar(caminho)
                    self.assertEqual(caminho.read_bytes(), anterior)
                    self.assertEqual(list(Path(pasta).iterdir()), [caminho])
