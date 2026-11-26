import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db, registrar_funcoes_sqlite
from app.main import app
from app.models.produto import Produto
from requisicoes_asgi import requisitar


class EstabilizacaoApiTest(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(engine.dispose)

    async def consultar(self, caminho, status=200, **parametros):
        obtido, corpo = await requisitar(caminho, **parametros)
        self.assertEqual(obtido, status)
        return json.loads(corpo)

    async def test_recortes_normalizados_consistentes(self):
        for categoria, relevancia, total in (
            (" IOGÚRTE  GREGÓ ", "  eSCÔPO\tPRINCIPAL ", 60),
            (" ", "\t", 298),
            ("%", "", 0),
            ("Iogurte_grego", "", 0),
        ):
            recorte = {"categoria_final": categoria, "relevancia": relevancia}
            produtos = await self.consultar("/produtos/", limite=1000, **recorte)
            dados = await self.consultar("/analises/estatisticas", **recorte)
            self.assertEqual(len(produtos), total)
            self.assertEqual(dados["total_produtos"], total)

    async def test_busca_parcial_literal_e_limites_finitos(self):
        for valor, total in (("  mÓRaNgO ", 48), ("%", 0), ("_", 0), (" ", 298)):
            produtos = await self.consultar("/produtos/", limite=1000, sabor=valor)
            self.assertEqual(len(produtos), total)
        for valor in ("inf", "-inf", "nan", "inválido"):
            await self.consultar("/produtos/", status=422, acucar_max=valor)
        await self.consultar("/produtos/", status=422, offset=2**63)

    async def test_alegacoes_positivas_negativas_e_ausentes(self):
        with tempfile.TemporaryDirectory() as pasta:
            temporario = create_engine(f"sqlite:///{Path(pasta) / 'teste.db'}")
            event.listen(temporario, "connect", registrar_funcoes_sqlite)
            Base.metadata.create_all(temporario)
            with Session(temporario) as db:
                db.add_all([
                    Produto(codigo_barras=str(i), alegacao_probiotica=valor)
                    for i, valor in enumerate(("Mencao identificada", "Nao identificada", None))
                ])
                db.commit()

            def sessao():
                with Session(temporario) as db:
                    yield db

            with patch.dict(app.dependency_overrides, {get_db: sessao}):
                for valor, codigos in (
                    ({"alegacao_probiotica": "true"}, ["0"]),
                    ({"alegacao_probiotica": "false"}, ["1"]),
                    ({}, ["0", "1", "2"]),
                ):
                    produtos = await self.consultar("/produtos/", **valor)
                    self.assertEqual([p["codigo_barras"] for p in produtos], codigos)
                dados = await self.consultar("/analises/estatisticas/alegacoes")
                self.assertEqual(dados["alegacoes"]["alegacao_probiotica"]["ausentes"], 1)
            temporario.dispose()
