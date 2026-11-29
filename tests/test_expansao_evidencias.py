import csv
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from openpyxl import load_workbook

from scripts.expandir_evidencias import ATIVO, COMERCIAL, NOME_BANCO, leitura, montar, validar
from scripts.snapshots import calcular_sha256


class ExpansaoEvidenciasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporario = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporario.cleanup)
        cls.antes = {p: calcular_sha256(p) for p in (ATIVO, COMERCIAL)}
        cls.pacote = montar(Path(temporario.name) / "candidata")
        cls.banco = cls.pacote / NOME_BANCO

    def test_preserva_integralmente_o_legado_e_bancos_ativos(self):
        with closing(leitura(self.banco)) as db, closing(leitura(ATIVO)) as original:
            validar(db, original)
            self.assertEqual(db.execute("SELECT count(*) FROM estudos_cientificos").fetchone(), (5,))
            self.assertEqual(db.execute("SELECT count(*) FROM respostas_individuais").fetchone(), (0,))
        for caminho, esperado in self.antes.items():
            self.assertEqual(calcular_sha256(caminho), esperado)

    def test_proveniencia_e_amostras(self):
        with closing(leitura(self.banco)) as db:
            origens = db.execute("""
                SELECT estudo,etapa,n_amostra,denominador FROM evidencias_extraidas
                WHERE variavel IN ('certamente compraria','compraria produtos zero lactose')
                ORDER BY etapa
            """).fetchall()
            self.assertEqual(origens, [(4, "prova", 50, None), (4, "questionario", 521, None)])
            rows = db.execute("""
                SELECT variavel,valor,status FROM resultados_agregados
                WHERE estudo=4 AND etapa='questionario' AND valor=27.3 ORDER BY variavel
            """).fetchall()
            self.assertEqual(rows, [("1 a 3 vezes por mês",27.3,"conflitante"),
                                    ("1 a 3 vezes por semana",27.3,"conflitante")])
            faltas, = db.execute("""
                SELECT count(*) FROM evidencias_extraidas
                WHERE trim(origem)='' OR trim(fonte)='' OR trim(metodo_extracao)=''
                   OR amostra IS NULL OR (doi IS NULL AND fonte NOT LIKE 'https://%')
            """).fetchone()
            self.assertEqual(faltas, 0)

    def test_restricoes_de_duplicidade_e_vinculo_entre_estudos(self):
        with closing(sqlite3.connect(":memory:")) as db, closing(leitura(self.banco)) as candidato:
            candidato.backup(db)
            db.execute("PRAGMA foreign_keys=ON")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("""
                    INSERT INTO resultados_agregados
                    SELECT id+100000,estudo,etapa,produto,grupo,categoria,variavel,
                           estatistica,valor,unidade,escala,denominador,fonte,origem,metodo_extracao,status,nota
                    FROM resultados_agregados WHERE id=1
                """)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE resultados_agregados SET produto='TD' WHERE estudo=2")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE resultados_agregados SET valor=101 WHERE unidade='%'")
            db.execute("UPDATE resultados_agregados SET valor=99 WHERE unidade='pontos' AND estatistica='média'")
            with closing(leitura(ATIVO)) as origem, self.assertRaisesRegex(ValueError, "fora da escala"):
                validar(db, origem)

    def test_exportacoes_manifesto_e_mapa(self):
        manifesto = json.loads((self.pacote / "manifesto.json").read_text(encoding="utf-8"))
        self.assertFalse(manifesto["ativada"])
        for arquivo, sha in manifesto["arquivos_sha256"].items():
            self.assertEqual(calcular_sha256(self.pacote / arquivo), sha)
        workbook = load_workbook(self.pacote / "evidencias_cientificas_v2_candidata.xlsx", read_only=True)
        try:
            self.assertTrue(all(len(aba) <= 31 for aba in workbook.sheetnames))
            self.assertIn("mapa_pof", workbook.sheetnames)
            self.assertIn("evidencias_extraidas", workbook.sheetnames)
        finally:
            workbook.close()
        with (self.pacote / "mapa_pof.csv").open(encoding="utf-8") as arquivo:
            mapa = list(csv.DictReader(arquivo))
        self.assertEqual({linha["estado"] for linha in mapa}, {"confirmada", "ambígua", "não encontrada"})
        self.assertTrue(any(linha["codigo"] == "7901203" and linha["modulo"] == "consumo pessoal"
                            and linha["descricao_oficial"] == "IOGURTE DESNATADO" for linha in mapa))
        with self.assertRaises(FileExistsError):
            montar(self.pacote)
