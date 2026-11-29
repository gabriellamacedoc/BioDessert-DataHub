import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from openpyxl import load_workbook

from scripts.ampliar_evidencias_v4 import BANCO, PLANILHA, V3, BANCO_V3, montar
from scripts.continuar_evidencias import ler_manifesto, preservar
from scripts.expandir_evidencias import ATIVO, COMERCIAL, leitura
from scripts.snapshots import calcular_sha256


@unittest.skipUnless((V3 / BANCO_V3).is_file(), "Pacote candidato v3 indisponível")
class ExpansaoEvidenciasV4Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporario = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporario.cleanup)
        cls.referencias = {p: calcular_sha256(p) for p in (V3/BANCO_V3,ATIVO,COMERCIAL)}
        cls.saida = montar(Path(temporario.name) / "v4")

    def test_preserva_bancos_e_integridade(self):
        for p,h in self.referencias.items():
            self.assertEqual(calcular_sha256(p),h)
        with closing(leitura(self.saida/BANCO)) as db, closing(leitura(V3/BANCO_V3)) as v3:
            preservar(db,v3)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchall(),[("ok",)])
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])
            self.assertEqual(db.execute("SELECT count(*) FROM estimativas_pof").fetchone(),(117,))

    def test_categorias_e_proveniencia(self):
        m = ler_manifesto(self.saida)
        self.assertFalse(m["ativada"])
        self.assertGreaterEqual(len(m["estudos_adicionados"]),15)
        self.assertIn(PLANILHA,m["arquivos_sha256"])
        livro = load_workbook(self.saida/PLANILHA,read_only=True)
        try:
            self.assertIn("ofertas_varejo_detalhadas",livro.sheetnames)
            self.assertIn("fundamentos_hipoteses",livro.sheetnames)
        finally:
            livro.close()
        with closing(leitura(self.saida/BANCO)) as db:
            self.assertEqual(db.execute("SELECT sum(linhas_importadas) FROM auditoria_microfontes").fetchone(),(0,))
            self.assertEqual(db.execute("SELECT count(*) FROM respostas_individuais").fetchone(),(0,))
            self.assertEqual(db.execute("SELECT count(DISTINCT papel) FROM fundamentos_hipoteses").fetchone(),(2,))
            self.assertEqual(db.execute("""
                SELECT count(*) FROM fundamentos_hipoteses WHERE estudo IS NULL AND fonte IS NULL
            """).fetchone(),(0,))
            self.assertEqual(db.execute("""
                SELECT n FROM amostras_estudo WHERE estudo=? AND codigo='clinico'
            """,(m["estudos_adicionados"]["peres"],)).fetchone(),(75,))

    def test_precos_por_massa_e_volume_e_duplicidade(self):
        with closing(leitura(self.saida/BANCO)) as origem, closing(sqlite3.connect(":memory:")) as db:
            origem.backup(db)
            db.execute("PRAGMA foreign_keys=ON")
            linhas = db.execute("""
                SELECT unidade,preco,quantidade,preco_por_100g,preco_por_100ml,disponibilidade
                FROM ofertas_varejo_detalhadas
            """).fetchall()
            self.assertEqual(len(linhas),23)
            for unidade,preco,qtd,massa,volume,estoque in linhas:
                self.assertIn("limite positivo",estoque)
                if unidade=="g":
                    self.assertAlmostEqual(massa,preco*100/qtd,delta=.0051)
                    self.assertIsNone(volume)
                else:
                    self.assertAlmostEqual(volume,preco*100/qtd,delta=.0051)
                    self.assertIsNone(massa)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO ofertas_varejo SELECT * FROM ofertas_varejo LIMIT 1")
