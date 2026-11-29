"""Regras das candidatas científicas com insumos exclusivamente fictícios."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from scripts.evidencias_v3.pof import calcular, numero, razao, revisar

RAIZ = Path(__file__).resolve().parents[1]


class RegrasHistoricasTest(unittest.TestCase):
    def test_mapa_pof_sintetico(self):
        with TemporaryDirectory() as pasta:
            mapa = Path(pasta) / "mapa.csv"
            mapa.write_text(
                "codigo,descricao_oficial,categoria,estado\n"
                "1000001,IOGURTE FICTÍCIO,iogurte,confirmada\n"
                "1000002,CREME FICTÍCIO,creme lácteo,ambígua\n"
                ",SEM CÓDIGO FICTÍCIO,sobremesa,não encontrada\n",
                encoding="utf-8",
            )
            self.assertEqual([linha["recorte"] for linha in revisar(mapa)],
                             ["principal", "excluído", "sem código"])
        self.assertEqual(numero(b"00001250", 1, 8, 3), 1.25)

    def test_estimativa_ponderada_e_supressao(self):
        desenho = {"estrato": {"a", "b"}}
        partes = {("estrato", "a"): (2, 1, 1), ("estrato", "b"): (12, 3, 1)}
        self.assertEqual(razao(partes, desenho), (3.5, 0.75, 2))
        unidades = [
            ("estrato", "a", 1, ["domínio fictício"], {"y": 2}),
            ("estrato", "b", 3, ["domínio fictício"], {"y": 4}),
        ]
        suprimida, = calcular(unidades, desenho, {"y": "g/dia"})
        publicada, = calcular(unidades * 15, desenho, {"y": "g/dia"})
        self.assertIsNone(suprimida["estimativa"])
        self.assertEqual((publicada["n_positivo"], publicada["estimativa"]), (30, 3.5))

    def test_esquemas_candidatos_e_vinculos(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                PRAGMA foreign_keys=ON;
                CREATE TABLE estudos_cientificos (id INTEGER PRIMARY KEY, doi TEXT);
                INSERT INTO estudos_cientificos VALUES (1,'10.0000/sintetico');
            """)
            for versao in ("v2", "v4"):
                esquema = RAIZ / "scripts" / f"evidencias_{versao}" / "esquema.sql"
                db.executescript(esquema.read_text(encoding="utf-8"))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO estudos_cientificos VALUES (2,'10.0000/SINTETICO')")
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchall(), [("ok",)])
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
