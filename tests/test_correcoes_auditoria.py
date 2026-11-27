import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from app.services import evidencias
from requisicoes_asgi import requisitar


class CorrecoesAuditoriaTest(IsolatedAsyncioTestCase):
    async def consulta(self, rota, **params):
        status, corpo = await requisitar(rota, **params)
        self.assertEqual(status, 200)
        return json.loads(corpo)

    async def test_fontes_sem_duplicidade(self):
        fontes = await self.consulta("/fontes")
        chaves = [fonte.get("doi") or fonte["url"] for fonte in fontes]
        self.assertEqual(len(chaves), len(set(chaves)))

    async def test_status_consistente_com_alertas_e_filtro(self):
        estatisticas = await self.consulta("/analises/estatisticas/inconsistencias")
        itens = estatisticas["inconsistencias"]["itens"]
        self.assertEqual(len(itens), 6)
        filtrados = await self.consulta("/produtos/", validacao="Revisão necessária")
        self.assertEqual({p["id"] for p in filtrados}, {p["id"] for p in itens})
        for item in itens:
            with self.subTest(gtin=item["codigo_barras"]):
                produto = await self.consulta(f"/produtos/{item['id']}")
                outro = await self.consulta(f"/produtos/codigo/{item['codigo_barras']}")
                self.assertEqual(produto, outro)
                self.assertEqual(produto["status_validacao_nutricional"], "Revisao necessaria")
                self.assertIsNone(produto[item["campo"]])

        confirmado = await self.consulta("/produtos/codigo/7898571520552")
        self.assertEqual(confirmado["status_validacao_nutricional"], "Validado por rotulo")
        self.assertEqual(confirmado["calcio_100g"], 0.080)

    async def afirmar_indisponivel(self, banco):
        with patch.object(evidencias, "BANCO", banco), self.assertLogs(evidencias.__name__, "ERROR"):
            for rota in ("/evidencias/resumo", "/evidencias/estudos", "/evidencias/sabores"):
                status, corpo = await requisitar(rota)
                self.assertEqual(status, 503)
                self.assertEqual(
                    json.loads(corpo),
                    {"detail": "Base de evidências científicas temporariamente indisponível."},
                )
            self.assertEqual((await self.consulta("/"))["versao"], "2.2.0")

    async def test_ciencia_ausente(self):
        with TemporaryDirectory() as pasta:
            banco = Path(pasta) / "ausente.db"
            await self.afirmar_indisponivel(banco)
            self.assertFalse(banco.exists())

    async def test_ciencia_corrompida(self):
        with TemporaryDirectory() as pasta:
            banco = Path(pasta) / "corrompido.db"
            banco.write_bytes(b"SQLite invalido")
            await self.afirmar_indisponivel(banco)
            self.assertEqual(banco.read_bytes(), b"SQLite invalido")

    async def test_ciencia_tabela_ausente(self):
        with TemporaryDirectory() as pasta:
            banco = Path(pasta) / "incompleto.db"
            with closing(sqlite3.connect(banco)):
                pass
            await self.afirmar_indisponivel(banco)

    async def test_ciencia_coluna_ausente(self):
        with TemporaryDirectory() as pasta:
            banco = Path(pasta) / "incompativel.db"
            with closing(sqlite3.connect(banco)) as conexao:
                conexao.execute("CREATE TABLE estudos_cientificos(id INTEGER PRIMARY KEY)")
            await self.afirmar_indisponivel(banco)
