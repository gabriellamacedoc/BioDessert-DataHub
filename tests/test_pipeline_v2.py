import csv
import io
import json
import runpy
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import closing, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from scripts.consolidar_base_v2 import classificar
from scripts.migrar_banco_v2 import importar
from scripts.snapshots import calcular_sha256, criar_pasta_snapshot, finalizar_snapshot

RAIZ = Path(__file__).resolve().parents[1]
PROCESSADOS = RAIZ / "data/processed"
CONSOLIDADO = PROCESSADOS / "base_consolidada_v2.csv"


def ler_csv(arquivo):
    return (
        pd.read_csv(arquivo, dtype={"codigo_barras": str})
        .set_index("codigo_barras")
        .sort_index()
        .sort_index(axis=1)
    )


class PipelineV2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(pasta.cleanup)
        cls.saida = Path(pasta.name) / "processados"
        resultado = subprocess.run(
            [sys.executable, "-m", "scripts.processar_base_v2", "--saida", str(cls.saida)],
            cwd=RAIZ, capture_output=True, text=True,
        )
        if resultado.returncode:
            raise RuntimeError(resultado.stdout + resultado.stderr)

    def conferir_etapa(self, nome, campos):
        arquivo = f"base_{nome}_v2.csv"
        dados = ler_csv(self.saida / arquivo)
        self.assertEqual(dados.shape, (298, campos - 1))
        self.assertTrue(dados.index.is_unique)
        pd.testing.assert_frame_equal(
            dados, ler_csv(PROCESSADOS / arquivo), check_exact=False, rtol=1e-12, atol=1e-14,
        )
        return dados

    def test_tratamento(self):
        dados = self.conferir_etapa("tratada", 64)
        self.assertTrue(dados.completude.between(0, 100).all())
        self.assertTrue(any(codigo.startswith("0") for codigo in dados.index))

    def test_validacao_preserva_originais(self):
        dados = self.conferir_etapa("validada", 68)
        relatorio = pd.read_csv(self.saida / "inconsistencias_v2.csv", dtype={"codigo_barras": str})
        self.assertEqual(Counter(relatorio.campo), {"sodio_100g": 3, "calcio_100g": 1})
        for alerta in relatorio.itertuples():
            self.assertTrue(pd.isna(dados.loc[alerta.codigo_barras, alerta.campo]))
            self.assertEqual(
                dados.loc[alerta.codigo_barras, f"{alerta.campo}_original"],
                alerta.valor_original,
            )

    def test_enriquecimento_e_alertas_de_acucares(self):
        dados = self.conferir_etapa("enriquecida", 86)
        self.assertEqual(dados.sabores_padronizados.notna().sum(), 171)
        alertas = dados[dados.alerta_acucares_adicionados]
        self.assertEqual(len(alertas), 4)
        self.assertTrue(alertas.acucares_adicionados_100g.isna().all())
        self.assertTrue(
            (alertas.acucares_adicionados_100g_original > alertas.acucares_100g + 0.5).all()
        )

    def test_classificacao_do_snapshot(self):
        dados = self.conferir_etapa("consolidada", 90)
        self.assertEqual(dados.relevancia_pesquisa.value_counts().to_dict(), {
            "Escopo principal": 269, "Fora do escopo": 23,
            "Escopo complementar": 5, "Revisao manual": 1,
        })


class ClassificacaoTest(unittest.TestCase):
    def test_categorias_intermediarias_e_exclusao(self):
        for nome, categoria, esperado in (
            ("Produto", "Iogurte grego", ("Iogurte grego", "Escopo principal")),
            ("Produto", "Leite fermentado", ("Leite fermentado", "Escopo principal")),
            ("Produto", "Pudim lacteo", ("Sobremesa lactea", "Escopo principal")),
            ("Queijo", "Iogurte grego", ("Queijo ou derivado", "Fora do escopo")),
        ):
            with self.subTest(nome=nome, categoria=categoria):
                resultado = classificar({
                    "nome": nome, "categoria": None, "categorias_tags": None,
                    "categoria_padronizada": categoria,
                })
                self.assertEqual(resultado[:2], esperado)


class ImportacaoTest(unittest.TestCase):
    def test_migracao_reimportacao_e_backup(self):
        with tempfile.TemporaryDirectory() as pasta, redirect_stdout(io.StringIO()):
            banco = Path(pasta) / "produtos.db"
            with CONSOLIDADO.open(encoding="utf-8-sig", newline="") as arquivo:
                registro = next(r for r in csv.DictReader(arquivo) if r["codigo_barras"].startswith("0"))
            codigo = registro["codigo_barras"]
            with closing(sqlite3.connect(banco)) as db, db:
                db.execute("CREATE TABLE produtos (id INTEGER PRIMARY KEY, codigo_barras TEXT UNIQUE, nome TEXT)")
                db.execute("INSERT INTO produtos VALUES (700, ?, 'Legado')", (codigo,))

            importar(CONSOLIDADO, banco)
            importar(CONSOLIDADO, banco)
            with closing(sqlite3.connect(banco)) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                self.assertEqual(db.execute("SELECT count(*), count(DISTINCT codigo_barras) FROM produtos").fetchone(), (298, 298))
                self.assertEqual(len(db.execute("PRAGMA table_info(produtos)").fetchall()), 91)
                self.assertEqual(
                    db.execute("SELECT id, nome FROM produtos WHERE codigo_barras = ?", (codigo,)).fetchone(),
                    (700, registro["nome"]),
                )
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("INSERT INTO produtos (codigo_barras) VALUES (?)", (codigo,))
            primeiro, segundo = sorted((banco.parent / "backups").glob("*.db"))
            with closing(sqlite3.connect(primeiro)) as db:
                self.assertEqual(db.execute("SELECT id, nome FROM produtos").fetchall(), [(700, "Legado")])
            with closing(sqlite3.connect(segundo)) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM produtos").fetchone(), (298,))

    def test_rejeita_csv_duplicado_sem_criar_banco(self):
        with tempfile.TemporaryDirectory() as pasta:
            banco = Path(pasta) / "produtos.db"
            duplicado = Path(pasta) / "duplicado.csv"
            with CONSOLIDADO.open(encoding="utf-8-sig", newline="") as original:
                leitor = csv.reader(original)
                campos, linha = next(leitor), next(leitor)
            with duplicado.open("w", newline="") as arquivo:
                csv.writer(arquivo).writerows((campos, linha, linha))
            with self.assertRaisesRegex(ValueError, "duplicado"):
                importar(duplicado, banco)
            self.assertFalse(banco.exists())


class SnapshotTest(unittest.TestCase):
    def test_coletor_grava_snapshot_versionado_sem_rede(self):
        with tempfile.TemporaryDirectory() as pasta, redirect_stdout(io.StringIO()):
            raiz = Path(pasta)
            anterior = raiz / "referencia.json"
            anterior.write_text(json.dumps({"produtos": [{"code": "01"}]}))
            checksum = calcular_sha256(anterior)
            sessao = Mock()
            sessao.get.return_value.json.return_value = {"products": [{"code": "02"}]}
            argumentos = [
                "ampliar_coleta", "--anterior", str(anterior),
                "--saida", str(raiz / "snapshots"), "--versao", "v2.1",
            ]
            with patch.object(sys, "argv", argumentos), patch(
                "requests.Session", return_value=sessao
            ), patch("time.sleep"):
                runpy.run_module("scripts.ampliar_coleta", run_name="__main__")
            manifesto, = (raiz / "snapshots").glob("v2.1/*/*/manifesto.json")
            dados = json.loads(manifesto.read_text())
            self.assertEqual(dados["registros"], 2)
            self.assertGreater(dados["consultas_registradas"], 0)
            self.assertEqual(dados["falhas"], [])
            self.assertEqual(dados["sha256"], calcular_sha256(manifesto.parent / "snapshot.json"))
            self.assertEqual(dados["snapshot_anterior"]["sha256"], checksum)
            self.assertEqual(calcular_sha256(anterior), checksum)

    def test_versionamento_checksum_e_protecao_contra_sobrescrita(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            data = datetime(2026, 11, 26, tzinfo=timezone.utc)
            destino = criar_pasta_snapshot(raiz, "v2.1", data)
            self.assertEqual(destino.parent.relative_to(raiz).as_posix(), "v2.1/2026-11-26")
            with self.assertRaises(FileExistsError):
                criar_pasta_snapshot(raiz, "v2.1", data)
            with self.assertRaises(ValueError):
                criar_pasta_snapshot(raiz, "../v2", data)
            anterior = raiz / "original.json"
            anterior.write_text("{}")
            dados = {
                "data_extracao": data.isoformat(), "produtos": [{"code": "01"}],
                "consultas": [], "falhas": [{"pagina": 1}],
            }
            parametros = dict(
                versao="v2.1", fonte="https://world.openfoodfacts.org/api/v2/search",
                anterior=anterior, sha256_anterior=calcular_sha256(anterior),
            )
            arquivo = finalizar_snapshot(destino, dados, **parametros)
            manifesto = json.loads((destino / "manifesto.json").read_text())
            self.assertEqual(manifesto["sha256"], calcular_sha256(arquivo))
            self.assertEqual(manifesto["registros"], 1)
            self.assertEqual(manifesto["falhas"], dados["falhas"])
            with self.assertRaises(FileExistsError):
                finalizar_snapshot(destino, {}, **parametros)
            self.assertEqual(json.loads(arquivo.read_text()), dados)
            self.assertEqual(anterior.read_text(), "{}")
