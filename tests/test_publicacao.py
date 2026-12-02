import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.main import criar_app
from app.services import evidencias
from scripts.preparar_freire_publico import preparar
from test_api import requisitar


class TestePublicacao(unittest.TestCase):
    def test_pacote_freire_preserva_so_as_tabelas_agregadas(self):
        esperado = evidencias.ler_evidencias()
        with TemporaryDirectory() as pasta:
            destino = Path(pasta) / "freire.sqlite3"
            destino.write_bytes(preparar(evidencias.BANCO))
            with closing(sqlite3.connect(f"{destino.as_uri()}?mode=ro", uri=True)) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                tabelas = {nome for nome, in db.execute("SELECT name FROM sqlite_master")}
                self.assertEqual(tabelas, set(evidencias.TABELAS))
                for tabela, registros in esperado.items():
                    campos = {nome for _, nome, *_ in db.execute(f'PRAGMA table_info("{tabela}")')}
                    self.assertEqual(campos, set(registros[0]))
            with patch.object(evidencias, "BANCO", destino):
                self.assertEqual(evidencias.ler_evidencias(), esperado)
                status, catalogo = requisitar("/dicionario", aplicacao=criar_app("publico"))
                self.assertEqual(status, 200)
                self.assertEqual(len(catalogo["variaveis"]), 188)

    def test_cors_aceita_apenas_origens_https_explicitas_no_modo_publico(self):
        for invalida in ("*", "http://example.org", "https://example.org/caminho", "https://user@example.org"):
            with self.subTest(origem=invalida), patch.dict("os.environ", {"BIODESSERT_CORS_ORIGINS": invalida}):
                with self.assertRaises(ValueError):
                    criar_app("publico")
                self.assertFalse(criar_app("local").user_middleware)

        with patch.dict("os.environ", {"BIODESSERT_CORS_ORIGINS": "https://example.org"}):
            middleware = criar_app("publico").user_middleware[0]
            self.assertEqual(middleware.kwargs, {"allow_origins": ["https://example.org"], "allow_methods": ["GET"]})
