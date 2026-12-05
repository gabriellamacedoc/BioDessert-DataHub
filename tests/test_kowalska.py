import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlencode


from app.kowalska import repositorio
from app.main import criar_app
from test_api import requisitar

ROTA = "/kowalska/"
TOTAIS = {
    "perfil-demografico": 12, "frequencia-consumo": 21, "barreiras": 35, "criterios-escolha": 18,
    "motivacoes": 20, "tipos-iogurte": 18, "preferencias-textura": 9, "formas-consumo": 12,
    "fontes-informacao": 30, "qualidade-percebida": 8, "interesse-inovacao": 0,
    "ingredientes-desejados": 9, "avaliacao-sensorial": 5, "ensaios-fisico-quimicos": 9,
    "testes-associacao": 31, "dicionario": 106, "auditoria": 52,
}


def consultar(rota, **filtros):
    return requisitar(ROTA + rota, query=urlencode(filtros))


class TesteKowalska(unittest.TestCase):
    def test_todas_as_rotas_e_contagens(self):
        for rota, esperado in TOTAIS.items():
            with self.subTest(rota=rota):
                status, pagina = consultar(rota)
                self.assertEqual(status, 200)
                self.assertEqual((pagina["fonte"], pagina["total"], len(pagina["dados"])),
                                 ("kowalska", esperado, esperado))
        status, resumo = consultar("resumo")
        self.assertEqual(status, 200)
        self.assertEqual((len(resumo["inventario"]), resumo["campos_documentados"]), (12, 106))
        self.assertEqual((resumo["resultados_agregados"], resumo["registros_auxiliares"],
                          resumo["variaveis_analiticas"]), (306, 43, 24))
        self.assertEqual({r["estado"] for r in resumo["indicadores"]}, {"conferido"})
        self.assertEqual([r["pct_participantes"] for r in resumo["indicadores"]], [42.6, 27.2, 56.3])
        status, metodo = consultar("metodologia")
        self.assertEqual(status, 200)
        self.assertEqual([c["n"] for c in metodo["componentes"]], [1002, 35, 3])
        self.assertEqual(metodo["fonte"]["id"], repositorio.DOI)
        self.assertEqual(metodo["fonte"]["licenca"], "CC BY-NC 4.0")
        self.assertEqual(metodo["fonte"]["deposito_licenca"], "CC BY-NC-ND 4.0")
        self.assertEqual(len(metodo["registros_auxiliares"]), 43)
        self.assertEqual(len(metodo["referencias_externas"]), 10)

    def test_recortes_combinados_sem_reconstruir_cruzamentos(self):
        casos = (
            ("frequencia-consumo", {"sexo": "Woman", "categoria": "Every day", "tabela": 1}, 45.8, 723),
            ("barreiras", {"residencia": "Zona rural", "categoria": "Intolerância à lactose", "tabela": 2}, 20, 30),
            ("criterios-escolha", {"faixa_etaria": "21–30", "categoria": "Composição",
                                  "estado_validacao": "conflitante"}, 24.5, 310),
            ("motivacoes", {"ocupacao": "Trabalhador", "categoria": "Taste impressions"}, 48.5, 454),
        )
        for rota, filtros, percentual, n in casos:
            with self.subTest(rota=rota):
                status, dados = consultar(rota, **filtros, componente="questionario")
                self.assertEqual(status, 200)
                linha, = dados["dados"]
                self.assertEqual((linha["pct_participantes"], linha["base"]["n"]), (percentual, n))
                self.assertIsNone(linha["contagem"])
        status, dados = consultar("perfil-demografico", sexo="Homem", variavel="sexo")
        self.assertEqual(status, 200)
        self.assertEqual(dados["dados"][0]["contagem"], 279)
        for rota, filtros in (
            ("frequencia-consumo", {"sexo": "Mulher", "residencia": "Rural"}),
            ("tipos-iogurte", {"sexo": "Mulher"}),
            ("interesse-inovacao", {"ocupacao": "Trabalhador"}),
            ("ensaios-fisico-quimicos", {"faixa_etaria": "31-40"}),
        ):
            self.assertEqual(consultar(rota, **filtros)[0], 422)

    def test_paginacao_ordem_e_parametros_invalidos(self):
        primeira = consultar("qualidade-percebida", limite=1, ordem="frequencia_desc")[1]
        segunda = consultar("qualidade-percebida", limite=1, offset=1, ordem="frequencia_desc")[1]
        fora = consultar("qualidade-percebida", limite=1, offset=80)[1]
        self.assertEqual([p["total"] for p in (primeira, segunda, fora)], [8, 8, 8])
        self.assertEqual([p["dados"][0]["contagem"] for p in (primeira, segunda)], [444, 440])
        self.assertEqual(fora["dados"], [])
        self.assertEqual(fora["offset"], 80)
        for query in ("limite=0", "limite=501", "offset=-1", "tabela=11", "figura=0",
                      "limite=2&limite=3", "componente=freire", "estado_validacao=incerto", "extra=1"):
            self.assertEqual(requisitar(ROTA + "barreiras", query=query)[0], 422)
        self.assertEqual(consultar("metodologia", limite=1)[0], 422)
        self.assertEqual(consultar("frequencia-consumo", tabela=2)[1]["total"], 0)

    def test_multiplas_e_inovacao(self):
        vitaminas, = consultar("qualidade-percebida", categoria="Vitamins")[1]["dados"]
        self.assertEqual((vitaminas["contagem"], vitaminas["pct_marcacoes"], vitaminas["pct_participantes"]),
                         (444, 17.1, 44.3))
        self.assertEqual((vitaminas["base"]["n"], vitaminas["base"]["n_marcacoes"]), (1002, 2592))
        vitaminas, = consultar("ingredientes-desejados", categoria="Vitaminas", figura=3,
                               estado_validacao="aproximado")[1]["dados"]
        self.assertEqual(vitaminas["pct_base_nao_explicitada"], 54.9)
        self.assertIsNone(vitaminas["base"]["n"])
        self.assertIsNone(vitaminas["base"]["n_marcacoes"])
        self.assertIsNone(vitaminas["pct_participantes"])
        self.assertIsNone(vitaminas["pct_marcacoes"])
        self.assertIsNone(vitaminas["contagem"])
        self.assertTrue(vitaminas["ressalvas"])
        resultado = consultar("interesse-inovacao", estado_validacao="conflitante")[1]
        self.assertEqual(resultado["dados"][0]["pct_participantes"], 80.4)
        self.assertEqual(set(resultado["conceitos"]), {"experimentar", "intencao_compra", "interesse", "aquisicao_efetiva"})
        self.assertIn("não foi medida", resultado["conceitos"]["aquisicao_efetiva"])
        self.assertEqual({nota["origem"]["pagina_impressa"] for nota in resultado["dados"][0]["ressalvas"]},
                         {793, 805, 808})

    def test_ressalvas_testes_estatisticos_e_nulos(self):
        idades = consultar("perfil-demografico", variavel="idade", estado_validacao="conflitante")[1]["dados"]
        self.assertEqual(len(idades), 4)
        self.assertIn("Under 15 years", {r["categoria"]["nome_original"] for r in idades})
        self.assertTrue(all(r["ressalvas"] for r in idades))
        teste, = consultar("testes-associacao", variavel="informacao", estratificacao="idade",
                           estado_validacao="conflitante")[1]["dados"]
        self.assertIsNone(teste["chi2"])
        self.assertIn("52.347.190", teste["literal"])
        self.assertTrue(teste["ressalvas"])
        teste, = consultar("testes-associacao", variavel="motivacao", tabela=4)[1]["dados"]
        self.assertIsNone(teste["p"])
        self.assertIsNone(teste["p_mc"])
        self.assertEqual((teste["p_limite"], teste["p_mc_limite"]), (.001, .001))
        indice, = consultar("avaliacao-sensorial", estado_validacao="conflitante")[1]["dados"]
        self.assertEqual((indice["valor"], indice["valor_recalculado"]), (4.41, 4.4005))
        ph, = consultar("ensaios-fisico-quimicos", estado_validacao="conflitante")[1]["dados"]
        self.assertEqual(ph["valor"], 6.6)
        self.assertIsNone(ph["base"]["n"])
        self.assertTrue(ph["ressalvas"])

    def test_catalogo_e_auditoria(self):
        _, dicionario = consultar("dicionario", tabela="resultado_agregado", ordem="campo")
        self.assertEqual((dicionario["total"], len(dicionario["variaveis_analiticas"])), (15, 24))
        self.assertEqual([r["campo"] for r in dicionario["dados"]], sorted(r["campo"] for r in dicionario["dados"]))
        self.assertIn("campo_tecnico", {r["natureza"] for r in dicionario["dados"]})
        self.assertIn("medida", {r["natureza"] for r in dicionario["dados"]})
        _, auditoria = consultar("auditoria", componente="laboratorio", estado_validacao="conflitante")
        self.assertIn("ph_66", {r["id"] for r in auditoria["dados"]})
        _, catalogo = requisitar("/dicionario", query="base=kowalska")
        self.assertEqual(catalogo["resumo"]["por_base"], {"kowalska": 106})
        self.assertEqual({r["nivel_acesso"] for r in catalogo["variaveis"]}, {"local"})

    def test_ausencia_banco_e_leitura_restrita(self):
        with repositorio.conectar() as db:
            with self.assertRaisesRegex(sqlite3.OperationalError, "readonly"):
                db.execute("DELETE FROM fonte")
        with TemporaryDirectory() as pasta, patch.object(repositorio, "BANCO", Path(pasta) / "ausente.sqlite3"):
            self.assertEqual(consultar("resumo")[0], 503)
            self.assertEqual(requisitar("/dicionario", query="base=kowalska")[0], 503)
            for query, base in (("base=pof", "pof"), ("base=freire", "freire")):
                status, catalogo = requisitar("/dicionario", query=query)
                self.assertEqual(status, 200)
                self.assertEqual(set(catalogo["resumo"]["por_base"]), {base})
            status, catalogo = requisitar("/dicionario")
            self.assertEqual((status, catalogo["resumo"]["campos"]), (200, 754))
            status, frente = requisitar("/frente-c/visao-geral")
            self.assertEqual((status, next(f["estado"] for f in frente["fontes"] if f["id"] == "kowalska")), (200, "indisponivel"))
            self.assertEqual(requisitar("/openapi.json", aplicacao=criar_app("local"))[0], 200)

    def test_openapi_e_modo_publico(self):
        status, esquema = requisitar("/openapi.json")
        self.assertEqual(status, 200)
        rotas = {r.removeprefix(ROTA) for r in esquema["paths"] if r.startswith(ROTA)}
        self.assertEqual(rotas, {*TOTAIS, "resumo", "metodologia"})
        for rota in rotas:
            operacao = esquema["paths"][ROTA + rota]["get"]
            self.assertEqual(operacao["x-nivel-acesso"], "local")
            self.assertIn("example", operacao["responses"]["200"]["content"]["application/json"])
        app_publico = criar_app("publico")
        with patch.object(repositorio, "conectar", side_effect=AssertionError("Leitura da base local")):
            for rota in rotas:
                self.assertEqual(requisitar(ROTA + rota, aplicacao=app_publico)[0], 404)
            status, esquema = requisitar("/openapi.json", aplicacao=app_publico)
            self.assertEqual(status, 200)
            self.assertFalse(any(r.startswith(ROTA) for r in esquema["paths"]))
            self.assertNotIn(repositorio.DOI, str(esquema))
            self.assertEqual(requisitar("/dicionario", query="base=kowalska", aplicacao=app_publico)[1]["variaveis"], [])
            for arquivo in ("793.pdf", "kowalska.sqlite3", "dicionario_de_dados.csv", "transcricao.txt"):
                self.assertEqual(requisitar(f"/data/kowalska/{arquivo}", aplicacao=app_publico)[0], 404)
