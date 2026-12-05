import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlencode

from app.fcq import repositorio
from app.main import criar_app
from test_api import requisitar

ROTA = "/fcq/"
ROTAS = {
    "resumo", "metodologia", "perfil-socioeconomico", "questionario", "dimensoes", "itens",
    "distribuicao-respostas", "estatisticas-descritivas", "escores-depositados", "ranking-dimensoes",
    "cruzamentos", "qualidade-dados", "dicionario", "auditoria",
}


def consultar(rota, **filtros):
    return requisitar(ROTA + rota, query=urlencode(filtros))


class TesteAPI_FCQ(unittest.TestCase):
    def test_rotas_metadados_e_exemplos(self):
        for rota in ROTAS:
            with self.subTest(rota=rota):
                status, _ = consultar(rota)
                self.assertEqual(status, 200)
        resumo = consultar("resumo")[1]
        self.assertEqual(resumo["fonte"]["doi"], "10.17632/4g5t95nnxf.2")
        self.assertEqual(resumo["fonte"]["licenca"], "CC BY 4.0")
        self.assertEqual(resumo["inventario"], {"tabelas": 12, "visoes": 10, "campos_documentados": 168,
                                              "campos_logicos": 51})
        self.assertIn("coincidiu", resumo["incompatibilidade_planilhas"])
        metodo = consultar("metodologia")[1]
        self.assertEqual(len(metodo["arquivos"]), 4)
        self.assertEqual(set(metodo["escala"]), set("1234567"))
        espec = requisitar("/openapi.json")[1]
        self.assertEqual(sum(len(ops) for ops in espec["paths"].values()), 78)
        self.assertEqual({r.removeprefix(ROTA) for r in espec["paths"] if r.startswith(ROTA)}, ROTAS)
        for rota in ROTAS:
            operacao = espec["paths"][ROTA + rota]["get"]
            self.assertEqual(operacao["x-nivel-acesso"], "local")
            self.assertIn("example", operacao["responses"]["200"]["content"]["application/json"])
        for pagina in ("/docs", "/redoc"):
            self.assertEqual(requisitar(pagina, raw=True)[0], 200)

    def test_mapeamento_e_estruturas(self):
        questionario = consultar("questionario")[1]
        self.assertEqual({r["estado_validacao"]: r["n"] for r in questionario["mapa"]},
                         {"aproximado": 30, "indisponivel": 6})
        self.assertEqual(consultar("dimensoes", estrutura="original")[1]["total"], 9)
        self.assertEqual(consultar("dimensoes", estrutura="depositada")[1]["total"], 8)
        self.assertEqual(consultar("itens", dimensao="orig_sensorial", estado_validacao="aproximado")[1]["total"], 4)
        indisponiveis = consultar("itens", estado_validacao="indisponivel")[1]["dados"]
        self.assertEqual(len(indisponiveis), 6)
        self.assertTrue(all(r["coluna_original"] is None for r in indisponiveis))
        resposta = consultar("distribuicao-respostas", item="FCQ#17", estado_validacao="indisponivel")[1]
        self.assertEqual(resposta["total"], 7)
        self.assertIsNone(resposta["dados"][0]["item"]["enunciado_pt"])
        self.assertEqual(consultar("itens", item="FCQ#37")[0], 422)

    def test_distribuicao_estatisticas_e_paginacao(self):
        distribuicao = consultar("distribuicao-respostas", item="FCQ#17")[1]["dados"]
        self.assertEqual([r["resposta"] for r in distribuicao], list(range(1, 8)))
        self.assertEqual(sum(r["n"] for r in distribuicao), 519)
        self.assertEqual(tuple(distribuicao[0][k] for k in ("n_base", "n_validos", "n_invalidos", "n_ausentes")),
                         (525, 519, 1, 5))
        self.assertAlmostEqual(sum(r["pct_validos"] for r in distribuicao), 100)
        primeiro = consultar("distribuicao-respostas", item="FCQ#29", limite=1, ordem="frequencia_desc")[1]
        segundo = consultar("distribuicao-respostas", item="FCQ#29", limite=1, offset=1, ordem="frequencia_desc")[1]
        self.assertEqual((primeiro["total"], segundo["offset"]), (7, 1))
        self.assertGreater(primeiro["dados"][0]["n"], segundo["dados"][0]["n"])
        item, = consultar("estatisticas-descritivas", item="FCQ#29")[1]["dados"]
        self.assertEqual((item["n_validos"], item["mediana"], item["minimo"], item["maximo"]), (524, 7, 1, 7))
        self.assertAlmostEqual(item["media"], 6.557252, places=6)
        self.assertAlmostEqual(item["desvio_padrao_amostral"], 0.817217, places=6)
        self.assertEqual(requisitar(ROTA + "itens", query="limite=1&limite=2")[0], 422)
        self.assertEqual(consultar("itens", limite=501)[0], 422)
        self.assertEqual(consultar("estatisticas-descritivas", escopo="escore_depositado", item="FCQ#1")[0], 422)

    def test_escores_sem_demografia_e_nulos(self):
        for rota in ("escores-depositados", "ranking-dimensoes", "estatisticas-descritivas"):
            for filtro in ("sexo", "faixa_etaria", "estado_civil", "filhos", "escolaridade", "renda"):
                with self.subTest(rota=rota, filtro=filtro):
                    self.assertEqual(consultar(rota, **{filtro: "0"})[0], 422)
        self.assertEqual(consultar("escores-depositados", dimensao="orig_saude")[0], 422)
        distribuicao = consultar("escores-depositados", dimensao="dep_1")[1]["dados"]
        vazio, = [r for r in distribuicao if r["estado"] == "ausente"]
        self.assertEqual((vazio["n"], vazio["n_base"], vazio["n_validos"]), (2, 525, 523))
        self.assertIsNone(vazio["valor_original"])
        self.assertIsNone(vazio["pct_validos"])
        lider, = consultar("ranking-dimensoes", limite=1)[1]["dados"]
        self.assertEqual((lider["dimensao_id"], lider["n_escore_6_ou_mais"]), ("dep_4", 374))

    def test_protecao_de_grupos_e_cruzamentos(self):
        grupos = consultar("perfil-socioeconomico")[1]["dados"]
        self.assertTrue(all(r["n"] >= 5 for r in grupos))
        self.assertEqual(consultar("perfil-socioeconomico", sexo="2")[1]["total"], 0)
        self.assertEqual(consultar("cruzamentos", faixa_etaria="<18")[1]["total"], 0)
        self.assertEqual(consultar("cruzamentos", sexo="1", escolaridade="4")[0], 422)
        estrato, = consultar("perfil-socioeconomico", renda="4", estado_validacao="aproximado")[1]["dados"]
        self.assertEqual((estrato["n"], estrato["n_base"], estrato["grupo"]), (199, 525, "4"))
        linha, = consultar("cruzamentos", sexo="1", item="FCQ#29", dimensao="orig_sensorial",
                           estado_validacao="aproximado")[1]["dados"]
        self.assertEqual(linha["n_base"], 320)
        self.assertGreaterEqual(linha["n_validos"], 5)
        with repositorio.conectar() as db:
            total, = db.execute("SELECT COUNT(*) FROM v_fcq_cruzamentos_brutos WHERE n_validos>=5").fetchone()
        self.assertEqual(total, 864)
        self.assertEqual(consultar("cruzamentos")[1]["total"], 756)
        self.assertEqual(consultar("perfil-socioeconomico", sexo="0")[1]["total"], 0)
        self.assertEqual(consultar("cruzamentos", sexo="0", item="FCQ#29")[1]["total"], 0)
        self.assertEqual(consultar("cruzamentos", estrato="sexo", escolaridade="4")[0], 422)
        sexo = consultar("cruzamentos", estrato="sexo", offset=20)[1]
        self.assertEqual(sexo["total"], 36)
        self.assertTrue(all(r["grupo"] == "1" and r["estrato"] == "sexo" for r in sexo["dados"]))
        idade, = consultar("estatisticas-descritivas", escopo="perfil_bruto")[1]["dados"]
        self.assertIsNone(idade["minimo"])
        self.assertIsNone(idade["maximo"])
        auditoria = consultar("auditoria")[1]["dados"]
        sexo_auditado, = [r for r in auditoria if r["tema"] == "Código de sexo sem rótulo"]
        self.assertIsNone(sexo_auditado["n_ocorrencias"])
        idade_auditada, = [r for r in auditoria if r["tema"] == "Faixas de idade"]
        self.assertNotIn("301", idade_auditada["descricao"])

    def test_qualidade_auditoria_dicionario_e_ausencia_de_identificadores(self):
        bruto = consultar("qualidade-dados")[1]["dados"][0]
        self.assertEqual(tuple(bruto[k] for k in ("n_registros", "n_validos", "n_invalidos", "n_ausentes",
                                                  "n_registros_completos")), (525, 18823, 9, 68, 491))
        auditoria = consultar("auditoria", estado_validacao="conflitante")[1]["dados"]
        self.assertTrue(auditoria)
        for rota in ("perfil-socioeconomico", "cruzamentos", "escores-depositados", "auditoria"):
            for r in consultar(rota)[1]["dados"]:
                self.assertTrue({"id_literal", "linha_excel", "idade_original"}.isdisjoint(r))
        catalogo = consultar("dicionario")[1]
        self.assertEqual((catalogo["total"], len(catalogo["variaveis_logicas"])), (168, 51))
        self.assertEqual(consultar("dicionario", objeto="view")[1]["total"], 78)
        self.assertEqual(consultar("dicionario", objeto="table")[1]["total"], 90)
        self.assertEqual(requisitar("/dicionario")[1]["resumo"]["campos"], 860)

    def test_banco_ausente_e_somente_leitura(self):
        with repositorio.conectar() as db, self.assertRaises(sqlite3.OperationalError):
            db.execute("DELETE FROM fcq_fonte")
        with TemporaryDirectory() as temp, patch.object(repositorio, "BANCO", Path(temp) / "ausente.sqlite3"):
            self.assertEqual(consultar("resumo")[0], 503)
            self.assertEqual(requisitar("/dicionario", query="base=fcq")[0], 503)
            self.assertEqual(requisitar("/dicionario")[1]["resumo"]["campos"], 692)
            status, resumo = requisitar("/frente-c/visao-geral")
            self.assertEqual(status, 200)
            self.assertEqual({r["id"]: r["estado"] for r in resumo["fontes"]},
                             {"pof": "disponivel", "freire": "disponivel", "kowalska": "disponivel",
                              "fcq": "indisponivel", "amazon": "disponivel"})

    def test_modo_publico_nao_consulta_fcq(self):
        app = criar_app("publico")
        with patch.object(repositorio, "conectar", side_effect=AssertionError("Leitura FCQ no modo público")):
            for rota in ROTAS:
                self.assertEqual(requisitar(ROTA + rota, aplicacao=app)[0], 404)
            spec = requisitar("/openapi.json", aplicacao=app)[1]
            self.assertEqual(sum(len(o) for o in spec["paths"].values()), 5)
            self.assertNotIn(repositorio.DOI, str(spec))
            self.assertEqual(requisitar("/dicionario", query="base=fcq", aplicacao=app)[1]["variaveis"], [])
            for arquivo in ("fcq.sqlite3", "raw_data_file.xls", "csv/fcq_resposta_bruta.csv"):
                self.assertEqual(requisitar("/data/fcq/" + arquivo, aplicacao=app)[0], 404)
