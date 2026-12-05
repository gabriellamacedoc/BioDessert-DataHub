import json
import os
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from amazon_sintetica import banco_sintetico
from app.amazon import repositorio
from app.main import criar_app
from test_api import requisitar


class TesteAmazon(unittest.TestCase):
    def setUp(self):
        pasta = Path(self.enterContext(TemporaryDirectory()))
        self.banco = pasta / "sintetico.sqlite"
        banco_sintetico(self.banco)
        self.enterContext(patch.dict(os.environ, {"BIODESSERT_AMAZON_DB_PATH": str(self.banco)}))

    def test_inventario_integridade_e_conexao_somente_leitura(self):
        status, resumo, headers = requisitar("/amazon/resumo", com_headers=True)
        self.assertEqual(status, 200)
        self.assertEqual(headers[b"cache-control"], b"no-store")
        self.assertEqual(resumo["inventario"]["visoes"], 1)
        self.assertEqual(resumo["indicadores"], dict(
            familias=2, produtos_revisados=2, referencias_diretas=2, referencias_com_alegacoes=1,
            avaliacoes=3, avaliacoes_elegiveis=2, avaliacoes_duplicadas=1, variantes=2,
            avaliacoes_revisadas=1, evidencias_etapa5=1, avaliacao_atributo=1,
        ))
        with repositorio.conectar() as db:
            self.assertEqual(db.execute("PRAGMA quick_check").fetchone()[0], "ok")
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("DELETE FROM familia")

    def test_rotas_e_validacao_de_filtros(self):
        rotas = {
            "produtos":"agrupar=categoria", "caracteristicas":"grupo=marca&natureza=projecao_original",
            "avaliacoes":"agrupar=variante", "percepcoes":"atributo=sabor", "experiencias":"tipo=sugestao_melhoria",
            "beneficios":"revisao=revisada", "qualidade":"secao=cobertura", "dicionario":"objeto=view",
        }
        for rota, query in rotas.items():
            with self.subTest(rota=rota):
                path = f"/amazon/{rota}"
                status, pagina, headers = requisitar(path, query=query + "&limite=1", com_headers=True)
                self.assertEqual(status, 200)
                self.assertEqual(headers[b"cache-control"], b"no-store")
                self.assertEqual(len(pagina["dados"]), 1)
                self.assertTrue(pagina["denominador"])
                self.assertEqual(requisitar(path, query=query + "&limite=1&limite=2")[0], 422)
                self.assertEqual(requisitar(path, query="extra=1")[0], 422)
                _, final = requisitar(path, query=query + "&offset=999999")
                self.assertEqual(final["dados"], [])
        self.assertEqual(requisitar("/amazon/percepcoes", query="polaridade=ruim")[0], 422)
        self.assertEqual(requisitar("/amazon/avaliacoes", query="asin=inválido")[0], 422)
        self.assertEqual(requisitar("/amazon/resumo", query="limite=1")[0], 422)

    def test_contagens_filtradas_e_bases(self):
        _, produtos = requisitar("/amazon/produtos", query="agrupar=categoria&limite=1")
        self.assertEqual(produtos["total"], 3)
        self.assertEqual(produtos["dados"][0]["denominador_n"], 2)
        _, produtos = requisitar("/amazon/produtos", query="agrupar=categoria&categoria=pudim")
        self.assertEqual(produtos["dados"][0]["denominador_n"], 1)
        query = "coorte=nova_sem_rotulo_iogurte"
        _, notas = requisitar("/amazon/avaliacoes", query=query)
        self.assertEqual(notas["dados"], [dict(grupo="4.0", avaliacoes_n=2, elegiveis_n=1,
                                              duplicadas_n=1, denominador_n=2)])
        _, resultado = requisitar("/amazon/percepcoes", query=query + "&atributo=sabor&polaridade=positiva")
        self.assertEqual(resultado["dados"][0]["denominador_n"], 1)
        _, beneficios = requisitar("/amazon/beneficios", query=query)
        self.assertEqual(beneficios["dados"][0]["denominador_n"], 1)
        self.assertEqual(beneficios["dados"][0]["validade_clinica"], "nao_avaliada")

    def test_qualidade_tem_contratos_por_secao(self):
        _, schema = requisitar("/openapi.json")
        resposta = schema["paths"]["/amazon/qualidade"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        secoes = {"metricas": "vp", "cobertura": "dados_json", "auditoria_polaridade": "denominador_n"}
        self.assertEqual(set(resposta["discriminator"]["mapping"]), set(secoes))
        for secao, campo in secoes.items():
            status, pagina = requisitar("/amazon/qualidade", query=f"secao={secao}")
            self.assertEqual((status, pagina["secao"]), (200, secao))
            self.assertIn(campo, pagina["dados"][0])
        self.assertEqual(requisitar("/amazon/qualidade", query="secao=desconhecida")[0], 422)

    def test_ausencia_ou_arquivo_invalido_isola_fonte(self):
        invalido = self.banco.with_name("invalido.sqlite")
        invalido.write_text("arquivo incompatível")
        for arquivo in (self.banco.with_name("ausente.sqlite"), invalido):
            with patch.dict(os.environ, {"BIODESSERT_AMAZON_DB_PATH": str(arquivo)}):
                status, erro = requisitar("/amazon/resumo")
                self.assertEqual(status, 503)
                self.assertNotIn(str(arquivo), erro["detail"])
                self.assertEqual(requisitar("/dicionario", query="base=amazon")[0], 503)
                self.assertEqual(requisitar("/pof/metadados")[0], 200)

    def test_documentacao_e_bloqueio_publico(self):
        _, local = requisitar("/openapi.json")
        amazon = {p: op["get"] for p, op in local["paths"].items() if p.startswith("/amazon/")}
        self.assertEqual(len(amazon), 10)
        self.assertTrue(all(op["x-nivel-acesso"] == "local" for op in amazon.values()))
        for path in ("/docs", "/redoc"):
            self.assertEqual(requisitar(path, raw=True)[0], 200)
        for banco in (self.banco, self.banco.with_name("ausente.sqlite")):
            with patch.dict(os.environ, {"BIODESSERT_AMAZON_DB_PATH": str(banco)}), patch.object(
                repositorio, "conectar", side_effect=AssertionError("Acesso público ao SQLite local")
            ):
                app = criar_app("publico")
                for path in (*amazon, "/data/amazon_piloto/etapa6/amazon_reviews.sqlite", "/static/amazon_reviews.sqlite"):
                    self.assertEqual(requisitar(path, aplicacao=app)[0], 404)
                status, dicionario = requisitar("/dicionario", aplicacao=app, query="base=amazon")
                if status == 200:
                    self.assertEqual(dicionario["variaveis"], [])
                else:
                    self.assertEqual(status, 503)  # A cópia agregada de Freire pode faltar num clone.
                _, publico = requisitar("/openapi.json", aplicacao=app)
                self.assertEqual(len(publico["paths"]), 5)
                self.assertTrue(set(amazon).isdisjoint(publico["paths"]))


@unittest.skipUnless(os.environ.get("BIODESSERT_AMAZON_MANIFESTO"), "Homologação do acervo local opcional")
class TesteAmazonHomologada(unittest.TestCase):
    def test_correspondencia_com_manifesto_local(self):
        caminho = Path(os.environ["BIODESSERT_AMAZON_MANIFESTO"])
        manifesto = json.loads(caminho.read_text(encoding="utf-8"))
        status, resumo = requisitar("/amazon/resumo")
        self.assertEqual(status, 200)
        self.assertEqual(resumo["indicadores"], manifesto["indicadores"])
        self.assertEqual(resumo["inventario"], manifesto["inventario"])
        for caso in manifesto["consultas"]:
            with self.subTest(rota=caso["rota"], query=caso["query"]):
                status, pagina = requisitar(caso["rota"], query=caso["query"])
                self.assertEqual(status, 200)
                self.assertLessEqual(pagina["total"], pagina["limite"])
                for campo, esperado in caso["somas"].items():
                    self.assertEqual(sum(row[campo] for row in pagina["dados"]), esperado)
        for path, query in (("/frente-c/visao-geral", ""), ("/dicionario", "base=amazon")):
            status, _, headers = requisitar(path, query=query, com_headers=True)
            self.assertEqual(status, 200)
            self.assertEqual(headers[b"cache-control"], b"no-store")
