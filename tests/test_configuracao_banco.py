import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.database import BANCO_PADRAO, BANCO_V2_0, RAIZ, VARIAVEL_BANCO


class ConfiguracaoBancoTest(unittest.TestCase):
    def executar(self, banco, codigo):
        return subprocess.run(
            [sys.executable, "-B", "-c", codigo], cwd=RAIZ,
            env={**os.environ, VARIAVEL_BANCO: str(banco)},
            capture_output=True, text=True,
        )

    def test_configuracao_serve_v20_e_abre_em_somente_leitura(self):
        resultado = self.executar(BANCO_V2_0, """
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from app.database import SessionLocal
from app.main import inicio
with SessionLocal() as db:
    assert inicio(db)["versao_dados"] == "2.0"
    try:
        db.execute(text("UPDATE produtos SET versao_base = '2.1'"))
    except OperationalError as erro:
        assert "readonly" in str(erro)
    else:
        raise AssertionError("Conexao deveria ser somente leitura")
""")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_caminho_inexistente_nao_cria_banco(self):
        with tempfile.TemporaryDirectory() as temporario:
            ausente = Path(temporario) / "ausente.db"
            resultado = self.executar(ausente, "from app.database import abrir_banco; abrir_banco()")
            self.assertNotEqual(resultado.returncode, 0)
            self.assertIn("Banco BioDessert indisponível", resultado.stderr)
            self.assertFalse(ausente.exists())

    def test_ids_e_integridade_do_banco_padrao(self):
        ids = []
        for banco in BANCO_V2_0, BANCO_PADRAO:
            with closing(sqlite3.connect(f"{banco.as_uri()}?mode=ro", uri=True)) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                self.assertEqual(len(db.execute("PRAGMA table_info(produtos)").fetchall()), 91)
                ids.append(dict(db.execute("SELECT codigo_barras, id FROM produtos")))
        self.assertEqual(len(ids[1]), 298)
        self.assertEqual(ids[0], ids[1])
