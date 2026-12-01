import json
import sqlite3
import subprocess
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.main import criar_app
from app.services import pof
from test_api import requisitar


class TesteModos(unittest.TestCase):
    def test_arquivos_restritos_fora_do_indice_git(self):
        if not (pof.ROOT / ".git").exists():
            self.skipTest("Auditoria do índice requer uma cópia Git.")
        arquivos = subprocess.check_output(["git", "ls-files", "-z"], cwd=pof.ROOT).decode().split("\0")
        restritos = [nome for nome in arquivos if nome.startswith(("data/", "backups/")) or
                     nome.endswith((".db", ".sqlite", ".sqlite3", ".zip", ".tar.gz"))]
        self.assertEqual(restritos, [])
        subprocess.run(["git", "check-ignore", "-q", "data/pof_2024_2025/tratados/aquisicoes.csv"],
                       cwd=pof.ROOT, check=True)

    def test_publicacao_usa_somente_tabela_fixa(self):
        app = criar_app("publico")
        with patch.object(pof, "conectar", side_effect=AssertionError("Acesso a microdados")):
            status, produto = requisitar("/pof/publico", aplicacao=app)
            self.assertEqual(status, 200)
            self.assertEqual(requisitar("/pof/metadados", aplicacao=app)[1]["modo"], "publico")
            self.assertEqual({v["base"] for v in requisitar("/fontes", aplicacao=app)[1]["variaveis"]}, {"freire"})
            self.assertEqual(requisitar("/preferencias", aplicacao=app)[1]["registros"], 84)
        self.assertEqual(set(produto), {"revisao", "categorias", "metodologia"})
        gerado = json.loads((pof.POF / "tratados/publicacao.json").read_text())
        self.assertEqual({k: produto[k] for k in gerado}, gerado)
        self.assertEqual(len(produto["categorias"]), 6)
        with pof.conectar() as db:
            for item in produto["categorias"]:
                with self.subTest(categoria=item["categoria"]):
                    self.assertEqual(set(item), {"categoria", "registros_amostrais_aproximados",
                        "despesa_media_mensal_por_uc_rs_aproximada"})
                    registros = db.execute("""
                        SELECT a.cod_upa, a.num_dom, a.valor_deflacionado_centavos,
                               a.fator_anualizacao, d.peso_final
                        FROM aquisicoes a JOIN produtos p USING(v9001)
                        JOIN domicilios d USING(cod_upa,num_dom)
                        WHERE p.categoria=?
                    """, (item["categoria"],)).fetchall()
                    casas = {}
                    for upa, dom, centavos, fator, peso in registros:
                        conta, valor = casas.get((upa, dom), (0, 0.0))
                        casas[upa, dom] = (conta + 1, valor + centavos * fator * peso / 1200)
                    despesa = sum(valor for _, valor in casas.values())
                    pesos = db.execute("""
                        SELECT sum(peso_final) FROM unidades_consumo
                        JOIN domicilios USING(cod_upa,num_dom)
                    """).fetchone()[0]
                    self.assertGreaterEqual(len(casas), 100)
                    self.assertLessEqual(max(cnt for cnt, _ in casas.values()) / len(registros), 0.10)
                    self.assertLessEqual(max(val for _, val in casas.values()) / despesa, 0.10)
                    self.assertLessEqual(abs(item["registros_amostrais_aproximados"] - len(registros)), 5)
                    self.assertLessEqual(abs(item["despesa_media_mensal_por_uc_rs_aproximada"] - despesa / pesos), 0.05)

    def test_publico_sem_rotas_detalhadas_arquivos_ou_cruzamentos(self):
        app = criar_app("publico")
        _, schema = requisitar("/openapi.json", aplicacao=app)
        self.assertEqual(set(schema["paths"]), {"/preferencias", "/fontes", "/pof/metadados", "/pof/publico", "/dicionario"})
        for rota in ("aquisicoes", "classificacao-incerta", "perfil", "painel", "geografia",
                     "indicadores", "categorias", "formas-aquisicao", "opcoes"):
            self.assertEqual(requisitar("/pof/" + rota, aplicacao=app)[0], 404)
        self.assertEqual(requisitar("/avaliacoes", "POST", {}, aplicacao=app)[0], 404)
        for arquivo in ("/data/backups/biodessert-antes-pof.tar.gz", "/data/evidencias_cientificas.db",
                        "/data/pof_2024_2025/tratados/aquisicoes.csv", "/static/Dados.zip"):
            self.assertEqual(requisitar(arquivo, aplicacao=app)[0], 404)
        for parametro in ("categoria=Coalhadas", "uf=26", "offset=0", "forma=1", "faixa=ate_2000"):
            self.assertEqual(requisitar("/pof/publico", query=parametro, aplicacao=app)[0], 422)

    def test_publicacao_ausente_e_arquivo_com_campo_restrito(self):
        app = criar_app("publico")
        with TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "publicacao.json"
            with patch.dict("os.environ", {"BIODESSERT_POF_PUBLICA_PATH": str(arquivo)}):
                self.assertEqual(requisitar("/pof/publico", aplicacao=app)[0], 503)
                arquivo.write_text(json.dumps({"revisao": "2026-11-30", "categorias": [{
                    "categoria": "Coalhadas", "registros_amostrais_aproximados": 120,
                    "despesa_media_mensal_por_uc_rs_aproximada": 0.1, "cod_upa": "260000000",
                }]}))
                self.assertEqual(requisitar("/pof/publico", aplicacao=app)[0], 503)

    def test_validacao_consistente_no_modo_local(self):
        for rota in ("aquisicoes", "classificacao-incerta", "perfil", "painel", "categorias"):
            for query in ("uf=19", "uf=26&uf=35", "desconhecido=1", "categoria=", "forma=12.5"):
                with self.subTest(rota=rota, query=query):
                    self.assertEqual(requisitar("/pof/" + rota, query=query)[0], 422)
        for rota in ("/pof/metadados", "/pof/opcoes", "/fontes", "/preferencias", "/avaliacoes"):
            self.assertEqual(requisitar(rota, "POST" if rota == "/avaliacoes" else "GET", query="x=1")[0], 422)
        status, resposta = requisitar("/pof/aquisicoes", query="uf=26&regiao=Sul&offset=5&limite=1")
        self.assertEqual((status, resposta["total"], resposta["dados"], resposta["offset"]), (200, 0, [], 5))
        self.assertEqual(requisitar("/pof/publico")[0], 422)

    def test_layout_incompleto_e_recuperacao(self):
        with TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "pof.sqlite3"
            with closing(sqlite3.connect(arquivo)) as db:
                for nome in pof.ESQUEMA:
                    db.execute(f"CREATE TABLE {nome} (invalida INTEGER)")
            with patch.dict("os.environ", {"BIODESSERT_POF_DB_PATH": str(arquivo)}):
                self.assertEqual(requisitar("/pof/opcoes")[0], 503)
                self.assertEqual(requisitar("/preferencias")[0], 200)
        self.assertEqual(requisitar("/pof/opcoes")[0], 200)

    def test_publico_por_padrao_e_modo_invalido_recusado(self):
        with patch.dict("os.environ") as ambiente:
            ambiente.pop("BIODESSERT_MODO", None)
            self.assertEqual(criar_app().state.modo, "publico")
        with patch.dict("os.environ", {"BIODESSERT_MODO": "erro"}):
            with self.assertRaises(ValueError):
                criar_app()
