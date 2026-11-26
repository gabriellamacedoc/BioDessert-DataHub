import csv
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path

from openpyxl import load_workbook

from app.database import BANCO_V2_0
from scripts.curar_base_v21 import CSV, NOME, exportar, importar_copia
from scripts.snapshots import calcular_sha256


def ler_csv(arquivo):
    with arquivo.open(encoding="utf-8-sig", newline="") as origem:
        return {r["codigo_barras"]: r for r in csv.DictReader(origem)}


class CuradoriaV21Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(pasta.cleanup)
        cls.saida = Path(pasta.name) / "v2_1"
        cls.sha_csv = calcular_sha256(CSV)
        cls.comparacao = exportar(CSV, cls.saida)
        cls.csv_curado = cls.saida / f"{NOME}.csv"

    def test_altera_apenas_valores_confirmados_e_metadados(self):
        antes = ler_csv(CSV)
        depois = ler_csv(self.csv_curado)
        self.assertEqual(set(antes), set(depois))
        self.assertEqual(len(depois), 298)
        correcoes = {
            "7898571520552": ("calcio_100g", "0.080"),
            "7891000244265": ("sodio_100g", "0.049"),
        }
        for codigo, registro in antes.items():
            esperado = {**registro, "versao_base": "2.1"}
            if codigo in correcoes:
                campo, valor = correcoes[codigo]
                self.assertEqual(esperado[campo], "")
                esperado[campo] = valor
                esperado["status_validacao_nutricional"] = "Validado por rotulo"
                esperado["observacao_nutricional"] = depois[codigo]["observacao_nutricional"]
            self.assertEqual(depois[codigo], esperado)
        self.assertEqual(calcular_sha256(CSV), self.sha_csv)
        with self.assertRaises(FileExistsError):
            exportar(CSV, self.saida)

    def test_exportacoes_trilha_e_checksum(self):
        dados = json.loads((self.saida / f"{NOME}.json").read_text())
        self.assertEqual(len(dados), 298)
        registros = {r["codigo_barras"]: r for r in dados}
        yorgus = registros["7898571520552"]
        nestle = registros["7891000244265"]
        self.assertEqual((yorgus["calcio_100g"], yorgus["calcio_100g_original"]), (0.080, 80))
        self.assertEqual((nestle["sodio_100g"], nestle["sodio_100g_original"]), (0.049, 19.6))
        self.assertIsNone(registros["7898061708538"]["sodio_100g"])

        livro = load_workbook(self.saida / f"{NOME}.xlsx", read_only=True)
        try:
            linhas = livro["Produtos"].values
            campos = next(linhas)
            produtos = {r[0]: dict(zip(campos, r, strict=True)) for r in linhas}
            self.assertEqual(len(produtos), 298)
            self.assertEqual(len(campos), 90)
            self.assertEqual(produtos["7898571520552"]["calcio_100g"], 0.080)
            self.assertEqual(produtos["7891000244265"]["sodio_100g"], 0.049)
            self.assertTrue(any(codigo.startswith("0") for codigo in produtos))
            self.assertEqual(len(list(livro["Correções"].values)), 3)
        finally:
            livro.close()

        trilha = ler_csv(self.saida / "correcoes_v2_1.csv")
        self.assertEqual(set(trilha), {"7898571520552", "7891000244265"})
        for registro in trilha.values():
            self.assertEqual(len(registro), 9)
            self.assertTrue(all(registro.values()))
            self.assertEqual(registro["unidade"], "g/100 g")

        manifesto = json.loads((self.saida / "manifesto_v2_1.json").read_text())
        self.assertEqual(manifesto["referencia"]["sha256"], self.sha_csv)
        for arquivo, checksum in manifesto["arquivos"].items():
            self.assertEqual(calcular_sha256(self.saida / arquivo), checksum)

    def test_impacto_nas_estatisticas(self):
        antes, depois = (self.comparacao[v] for v in ("v2.0", "v2.1"))
        self.assertEqual(antes["completude_essencial"], depois["completude_essencial"])
        self.assertEqual(antes["inconsistencias"]["valores_sinalizados"], 8)
        self.assertEqual(depois["inconsistencias"]["valores_sinalizados"], 6)
        self.assertEqual(
            {r["codigo_barras"] for r in depois["pendencias"]},
            {"7898061708538", "7891000305812", "7896625211142",
             "7622201684525", "7891000329665", "7891025123361"},
        )
        for recorte in ("nutricao_geral", "nutricao_escopo_principal"):
            for campo, originais in antes[recorte].items():
                curados = depois[recorte][campo]
                valor = {"calcio_100g": 0.080, "sodio_100g": 0.049}.get(campo)
                if valor is None:
                    self.assertEqual(originais, curados)
                else:
                    self.assertEqual(curados["validos"], originais["validos"] + 1)
                    media = (originais["media"] * originais["validos"] + valor) / curados["validos"]
                    self.assertAlmostEqual(curados["media"], media, places=14)

    def test_importacao_separada_preserva_ids_e_origem(self):
        banco = self.saida / "curado_teste.db"
        checksum = calcular_sha256(BANCO_V2_0)
        with redirect_stdout(StringIO()):
            importar_copia(BANCO_V2_0, self.csv_curado, banco)
        with closing(sqlite3.connect(banco)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(len(db.execute("PRAGMA table_info(produtos)").fetchall()), 91)
            self.assertEqual(db.execute("SELECT count(*) FROM produtos").fetchone(), (298,))
            self.assertEqual(db.execute(
                "SELECT calcio_100g, calcio_100g_original FROM produtos WHERE codigo_barras='7898571520552'"
            ).fetchone(), (0.080, 80))
            self.assertEqual(db.execute(
                "SELECT sodio_100g, sodio_100g_original FROM produtos WHERE codigo_barras='7891000244265'"
            ).fetchone(), (0.049, 19.6))
            self.assertEqual(db.execute(
                "SELECT sodio_100g, sodio_100g_original FROM produtos WHERE codigo_barras='7898061708538'"
            ).fetchone(), (None, 37))
            ids = dict(db.execute("SELECT codigo_barras, id FROM produtos"))
        with closing(sqlite3.connect(f"{BANCO_V2_0.as_uri()}?mode=ro", uri=True)) as origem:
            self.assertEqual(ids, dict(origem.execute("SELECT codigo_barras, id FROM produtos")))
        self.assertEqual(calcular_sha256(BANCO_V2_0), checksum)
