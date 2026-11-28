import hashlib
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from app.main import app
from requisicoes_asgi import requisitar
from scripts.consolidar_estavel import ARQUIVO, montar


class ConsolidacaoTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.pasta = Path(temp.name) / "distribuicao"
        config = patch.dict(os.environ, {"BIODESSERT_RELEASE_PATH": str(self.pasta)})
        self.addCleanup(config.stop)
        config.start()

    async def test_distribuicao_ausente_e_corrompida(self):
        self.assertEqual((await requisitar("/bases/resumo"))[0], 503)
        montar(self.pasta)
        self.assertEqual((await requisitar("/bases/resumo"))[0], 200)
        (self.pasta / ARQUIVO).write_bytes(b"SQLite corrompido")
        self.assertEqual((await requisitar("/bases/catalogo"))[0], 503)
        self.assertEqual((await requisitar("/openapi.json"))[0], 200)

    async def test_filtros_paginacao_e_erros(self):
        montar(self.pasta)
        with closing(sqlite3.connect(self.pasta / ARQUIVO)) as db, db:
            db.executemany("INSERT INTO consumo VALUES (?,?,?,?,?,?,?)", [
                (1, 1, "Exercício de paginação", 2, 2, 15, "https://example.org"),
                (2, 2, "Exercício de filtragem", 1, 1, 9, "https://example.org"),
            ])
        p = self.pasta / "manifesto.json"
        manifesto = json.loads(p.read_text())
        manifesto["sha256"] = hashlib.sha256((self.pasta / ARQUIVO).read_bytes()).hexdigest()
        p.write_text(json.dumps(manifesto))
        status, corpo = await requisitar("/bases/consumo", limite=1, offset=1)
        self.assertEqual(status, 200)
        dados = json.loads(corpo)
        self.assertEqual((dados["total"], dados["itens"][0]["id"]), (2, 2))
        _, corpo = await requisitar("/bases/consumo", codigo_usda=1)
        self.assertEqual(json.loads(corpo)["total"], 1)
        for base, params in [
            ("consumo", {"limite": 101}), ("consumo", {"offset": -1}),
            ("consumo", {"marca": "inválido"}), ("ciencia", {"estudo": 2**63}), ("outra", {}),
        ]:
            self.assertEqual((await requisitar(f"/bases/{base}", **params))[0], 422)

    async def test_painel_e_contrato(self):
        montar(self.pasta)
        status, html = await requisitar("/dashboard/index.html")
        self.assertEqual(status, 200)
        self.assertIn(b"consolidacao.js", html)
        self.assertEqual((await requisitar("/dashboard/consolidacao.js"))[0], 200)
        for base in ("ciencia", "consumo", "catalogo", "mercado", "avaliacoes"):
            status, corpo = await requisitar(f"/bases/{base}")
            self.assertEqual((status, json.loads(corpo)["total"]), (200, 0))
        self.assertEqual(app.openapi()["info"]["version"], "2.2.0")
