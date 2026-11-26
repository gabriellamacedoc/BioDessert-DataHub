import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts.coletar_v3 import coletar, consultar, prioridades
from scripts.montar_candidata_v3 import incorporar


class ExpansaoV3Test(unittest.TestCase):
    def test_termos_multilingues(self):
        produto = {
            "product_name_es": "Yogur griego de frutos rojos y pistacho, sin azúcares añadidos",
            "ingredients_text": "prebiotic fibre",
            "product_name_pt": "Iogurte proteico",
        }
        self.assertTrue({"grego", "frutas_vermelhas", "pistache", "sem_adicao_acucar",
                         "prebiotico", "fibras", "proteico"} <= set(prioridades(produto)))

    def test_503_nao_dispara_nova_requisicao(self):
        sessao = Mock()
        sessao.get.return_value.status_code = 503
        sessao.get.return_value.headers = {"Retry-After": "42"}
        registrar = Mock()
        self.assertEqual(consultar(sessao, {}, Mock(), registrar), (None, 42))
        sessao.get.assert_called_once()
        registrar.assert_called_once_with(1, "limite_ou_indisponibilidade", 503)

    def test_deduplica_pais_e_retoma(self):
        existente = {"code": "7890000000001"}
        novo = {"code": "7890000000002", "countries_tags": ["en:brazil"], "product_name": "Iogurte morango"}
        estrangeiro = {"code": "7890000000003", "countries_tags": ["en:argentina"]}
        sessao = Mock()
        sessao.get.return_value.status_code = 200
        sessao.get.return_value.json.return_value = {
            "products": [dict(existente, countries_tags=["en:brazil"]), novo, novo, estrangeiro]
        }
        estado = {"produtos": [existente], "codigos_referencia": [existente["code"]],
                  "consultas": [], "falhas": []}
        with tempfile.TemporaryDirectory() as pasta, patch("scripts.coletar_v3.time.sleep"):
            checkpoint = Path(pasta) / "progresso.json"
            coletar(sessao, estado, checkpoint, limite=2, tamanho=20, meta=5)
            self.assertEqual(estado["consultas"][0]["novos_unicos"], 1)
            self.assertEqual(estado["consultas"][0]["duplicados"], 2)
            self.assertEqual(estado["consultas"][0]["descartados"], 1)
            coletar(sessao, estado, checkpoint, limite=2, tamanho=20, meta=5)
            self.assertEqual([c["indice"] for c in estado["consultas"]], [0, 1])
        self.assertEqual([p["code"] for p in estado["produtos"]], [existente["code"], novo["code"]])

    def test_triagem_e_preservacao_de_correcao(self):
        base = [{"codigo_barras": "01", "calcio_100g": "0.080", "versao_base": "2.1"}]
        modelo = {"nome": "Iogurte", "completude": "90", "categoria_final": "Iogurte",
                  "relevancia_pesquisa": "Escopo principal", "sabores_padronizados": "",
                  "data_extracao": "2026-11-26"}
        tratados = [
            {**modelo, "codigo_barras": "01", "calcio_100g": ""},
            {**modelo, "codigo_barras": "02"},
            {**modelo, "codigo_barras": "03", "relevancia_pesquisa": "Fora do escopo"},
        ]
        novos, triagem = incorporar(base, tratados, {
            "02": {"product_name_es": "Yogur de mora y pistacho"},
            "03": {},
        })
        self.assertEqual(novos[0]["calcio_100g"], "0.080")
        self.assertEqual(base[0]["versao_base"], "2.1")
        self.assertEqual(novos[1]["sabores_padronizados"], "Amora, Pistache")
        self.assertEqual([l["aceito"] for l in triagem], [True, False])
