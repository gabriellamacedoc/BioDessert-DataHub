"""Contratos executados com registros fictícios, em bancos descartáveis."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import unittest
from contextlib import closing

from app.main import app
from scripts.inicializar_demo import criar

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from requisicoes_asgi import requisitar
from test_consolidacao import ConsolidacaoTest
from test_expansao_v3 import ExpansaoV3Test


def setUpModule():
    catalogo = Path(os.environ["BIODESSERT_DB_PATH"])
    criar(catalogo.parent)
    with closing(sqlite3.connect(catalogo)) as db, db:
        db.executemany(
            """INSERT INTO produtos
            (id,codigo_barras,nome,marca,marca_padronizada,categoria_final,relevancia_pesquisa,versao_base,sodio_100g)
            VALUES (?,?,?,'Marca fictícia','Marca fictícia','Iogurte grego','Escopo principal','sintética',?)""",
            [(1, "0001", "Iogurte Ácido 10%", 25), (2, "0002", "Iogurte Natural", 50)],
        )
    evidencias = Path(os.environ["BIODESSERT_EVIDENCIAS_DB_PATH"])
    with closing(sqlite3.connect(evidencias)) as db, db:
        db.execute("""INSERT INTO estudos_cientificos (id,titulo,fonte)
                    VALUES (1,'Estudo sintético','https://example.org/estudo-sintetico')""")
        db.execute("""INSERT INTO preferencias_sabores
                    (id,id_estudo,variavel,fonte,pagina,status_validacao)
                    VALUES (1,1,'Sabor fictício','https://example.org/estudo-sintetico',2,'sintético')""")
    release = Path(os.environ["BIODESSERT_RELEASE_PATH"])
    banco = release / "consolidado.db"
    with closing(sqlite3.connect(banco)) as db, db:
        db.execute("""INSERT INTO ciencia
                    (id,estudo,etapa,categoria,variavel,estatistica,valor,unidade,fonte,localizador)
                    VALUES (1,1,'sintética','exemplo','variável fictícia','média',2,'pontos',
                    'https://example.org/estudo-sintetico','Tabela fictícia 1')""")
    arquivo = release / "manifesto.json"
    manifesto = json.loads(arquivo.read_text())
    manifesto.update(versao="sintetica", sha256=hashlib.sha256(banco.read_bytes()).hexdigest(),
                     contagens={"ciencia": {"conferidos": 1}}, notas={"origem": "Dados fictícios"})
    arquivo.write_text(json.dumps(manifesto), encoding="utf-8")


class ContratoSinteticoTest(unittest.IsolatedAsyncioTestCase):
    async def consultar(self, caminho, status=200, **parametros):
        recebido, corpo = await requisitar(caminho, **parametros)
        self.assertEqual(recebido, status, corpo)
        return json.loads(corpo)

    async def test_rotas_get_e_dashboard(self):
        rotas = app.openapi()["paths"]
        self.assertEqual(len(rotas), 27)
        for rota in rotas:
            with self.subTest(rota=rota):
                caminho = rota.format(id=1, codigo_barras="0001", secao="categorias", base="ciencia")
                await self.consultar(caminho)
        for caminho in ("/dashboard/", "/dashboard/consolidacao.js", "/docs"):
            self.assertEqual((await requisitar(caminho))[0], 200)

    async def test_filtros_normalizados_paginacao_validacao(self):
        produtos = await self.consultar("/produtos/", nome="acido", marca="MARCA FICTICIA", limite=1)
        self.assertEqual([produto["id"] for produto in produtos], [1])
        produtos = await self.consultar("/produtos/", nome="%")
        self.assertEqual([produto["id"] for produto in produtos], [1])
        produtos = await self.consultar("/produtos/", limite=1, offset=1)
        self.assertEqual([produto["id"] for produto in produtos], [2])
        await self.consultar("/produtos/", 422, limite=0)
        await self.consultar("/produtos/999", 404)

    async def test_proveniencia_cientifica_e_consolidada(self):
        estudo = await self.consultar("/evidencias/estudos/1")
        self.assertEqual(estudo["titulo"], "Estudo sintético")
        secao, = await self.consultar("/evidencias/sabores")
        self.assertEqual((secao["id_estudo"], secao["fonte"], secao["pagina"]), (1, estudo["fonte"], 2))
        manifesto = await self.consultar("/bases/resumo")
        self.assertEqual((manifesto["estado"], manifesto["versao"]), ("demonstracao", "sintetica"))
        dados = await self.consultar("/bases/ciencia", estudo=1, unidade="pontos")
        self.assertEqual(dados["total"], 1)
        self.assertEqual(dados["itens"][0]["localizador"], "Tabela fictícia 1")
        self.assertEqual((await self.consultar("/bases/ciencia", estudo=2))["itens"], [])
        await self.consultar("/bases/ciencia", 422, marca="Inválida")

    def test_integridade_e_bancos_somente_leitura(self):
        bancos = [Path(os.environ[chave]) for chave in
                  ("BIODESSERT_DB_PATH", "BIODESSERT_EVIDENCIAS_DB_PATH")]
        bancos.append(Path(os.environ["BIODESSERT_RELEASE_PATH"]) / "consolidado.db")
        for banco in bancos:
            with closing(sqlite3.connect(f"{banco.as_uri()}?mode=ro", uri=True)) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchall(), [("ok",)])
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        from app.database import abrir_banco
        with closing(abrir_banco()) as db, self.assertRaises(sqlite3.OperationalError):
            db.execute("DELETE FROM produtos")
