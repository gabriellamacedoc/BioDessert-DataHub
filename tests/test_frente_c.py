import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.amazon import repositorio as repositorio_amazon
from app.fcq import repositorio as repositorio_fcq
from app.frente_c import servico
from app.frente_c.modelos import VisaoGeral
from app.kowalska import repositorio
from app.main import criar_app
from app.pof_analitica.modelos import Indicadores
from app.services import evidencias, pof
from test_api import requisitar

ROTA = "/frente-c/visao-geral"
TEMAS = [
    "Visão geral", "Aquisição e mercado", "Preferências dos consumidores",
    "Comportamento e percepções", "Desenvolvimento de produtos", "Dados, fontes e metodologia",
]


class TesteFrenteC(unittest.TestCase):
    def test_visao_geral_reutiliza_as_cinco_fontes_separadamente(self):
        status, dados = requisitar(ROTA)
        self.assertEqual(status, 200)
        modelo = VisaoGeral.model_validate(dados)
        self.assertEqual([f.id for f in modelo.fontes], ["pof", "freire", "kowalska", "fcq", "amazon"])
        self.assertEqual(modelo.fontes[0].filtros_aplicados, {"recorte": "conservador"})
        self.assertEqual(modelo.fontes[1].filtros_aplicados, {})
        self.assertEqual([s.tema for s in modelo.secoes], [
            "contexto_economico", "sabores", "ingredientes_funcionais", "motivacoes", "barreiras", "percepcoes",
            "consumo_declarado",
        ])
        cards = {c.id: c for s in modelo.secoes for c in s.cartoes}
        self.assertEqual(len(cards), 16)
        self.assertTrue(all(c.fonte == s.fonte for s in modelo.secoes for c in s.cartoes))
        self.assertTrue(all(c.unidade and c.limitacao and c.consulta_detalhada for c in cards.values()))
        self.assertEqual((cards["aquisicao_media"].resultado, cards["desembolso_medio"].resultado), (13.90, 13.71))
        self.assertEqual(cards["aquisicao_media"].precisao_estatistica, "nao_determinada")
        self.assertEqual(cards["aquisicao_media"].denominador.unidade, "UCs ponderadas")
        self.assertEqual((cards["morango"].resultado, cards["morango"].unidade), (50, "menções"))
        self.assertIsNone(cards["morango"].denominador)
        self.assertEqual((cards["preco"].estado_resultado, cards["preco"].margem_editorial), ("aproximado", 2))
        self.assertIsNone(cards["preco"].precisao_estatistica)
        self.assertEqual(cards["consistencia_e_sabor"].unidade, "% do corpus textual")
        self.assertEqual(cards["consumo_diario_kowalska"].resultado, 42.6)
        self.assertEqual(cards["consumo_diario_kowalska"].denominador.valor, 1002)
        self.assertEqual({c.estado_validacao for c in modelo.secoes[-1].cartoes}, {"conferido"})
        self.assertTrue(all(":" not in c.id for c in cards.values()))

    def test_indisponibilidade_por_fonte_e_validacao_de_filtros(self):
        with TemporaryDirectory() as pasta:
            ausente = str(Path(pasta) / "ausente.sqlite3")
            with patch.dict("os.environ", {"BIODESSERT_POF_DB_PATH": ausente}):
                status, dados = requisitar(ROTA)
                self.assertEqual(status, 200)
                self.assertEqual(dados["fontes"][0]["estado"], "indisponivel")
                self.assertEqual(dados["secoes"][0]["cartoes"], [])
                self.assertTrue(dados["secoes"][1]["cartoes"])
                with patch.object(evidencias, "BANCO", Path(ausente)):
                    status, dados = requisitar(ROTA)
                    self.assertEqual(status, 200)
                    self.assertEqual([f["estado"] for f in dados["fontes"]],
                                     ["indisponivel", "indisponivel", "disponivel", "disponivel", "disponivel"])
                    with (
                        patch.object(repositorio, "BANCO", Path(ausente)),
                        patch.object(repositorio_fcq, "BANCO", Path(ausente)),
                        patch.object(repositorio_amazon, "BANCO", Path(ausente)),
                    ):
                        self.assertEqual(requisitar(ROTA)[0], 503)
            with patch.object(evidencias, "BANCO", Path(ausente)):
                status, dados = requisitar(ROTA)
                self.assertEqual(status, 200)
                self.assertEqual(dados["fontes"][1]["estado"], "indisponivel")
                self.assertTrue(dados["secoes"][0]["cartoes"])
        for query in ("uf=26", "categoria=Coalhadas&dimensao=necessidades_e_percepcoes", "extra=1&extra=2"):
            self.assertEqual(requisitar(ROTA, query=query)[0], 422)

    def test_zero_e_sem_registros_sao_conceitos_distintos(self):
        total = Indicadores(
            grupo="total", rotulo="Total", registros_amostrais=0, ucs_distintas_com_registro=0,
            ucs_amostrais_dominio=2, ucs_ponderadas_dominio=10, ucs_ponderadas_com_registro=0,
            proporcao_ponderada_ucs_com_registro=0, valor_mensal_expandido_rs=0,
            valor_monetario_mensal_expandido_rs=0, valor_nao_monetario_mensal_expandido_rs=0,
            valor_outras_formas_mensal_expandido_rs=0, valor_medio_mensal_aquisicao_por_uc_rs=0,
            desembolso_medio_mensal_por_uc_rs=0, participacao_categoria_no_valor=None,
        )
        self.assertTrue(all(c.resultado == 0 and c.estado_resultado == "sem_registros"
                            for c in servico.cartoes_pof(total, [])))
        observado = total.model_copy(update={"registros_amostrais": 1})
        self.assertEqual(servico.cartoes_pof(observado, [])[1].estado_resultado, "disponivel")

    def test_dicionario_conserva_o_json_e_vincula_apenas_localmente(self):
        status, dados, headers = requisitar("/dicionario", com_headers=True)
        self.assertEqual(status, 200)
        self.assertEqual(set(dados), {"variaveis", "resumo"})
        self.assertEqual(dados["resumo"]["campos"], 860)
        self.assertIn(b"</kowalska/dicionario>", headers[b"link"])
        self.assertIn(b"</pof/analitica/indicadores>", headers[b"link"])
        self.assertIn(b"</freire/indicadores>", headers[b"link"])
        _, _, headers = requisitar("/dicionario", query="base=freire", com_headers=True)
        self.assertEqual(headers[b"link"], b'</freire/indicadores>; rel="related"')
        _, _, headers = requisitar("/dicionario", aplicacao=criar_app("publico"), com_headers=True)
        self.assertNotIn(b"link", headers)

    def test_swagger_tematico_e_publicacao(self):
        local = requisitar("/openapi.json")[1]
        self.assertEqual([g["name"] for g in local["tags"]], TEMAS)
        for rota, metodos in local["paths"].items():
            for op in metodos.values():
                with self.subTest(rota=rota):
                    self.assertEqual(len(op["tags"]), 1)
                    self.assertIn(op["tags"][0], TEMAS)
                    self.assertIn(op["x-nivel-acesso"], ("local", "local_e_publico"))
        visao = local["paths"][ROTA]["get"]
        resposta = visao["responses"]["200"]["content"]["application/json"]
        self.assertEqual(resposta["schema"]["$ref"], "#/components/schemas/VisaoGeral")
        VisaoGeral.model_validate(resposta["examples"]["cartaoPof"]["value"])
        self.assertIn("links", local["paths"]["/dicionario"]["get"]["responses"]["200"])
        params = local["paths"]["/pof/aquisicoes"]["get"]["parameters"]
        self.assertEqual(next(p["example"] for p in params if p["name"] == "uf"), "26")
        publicado = criar_app("publico")
        with patch.object(pof, "conectar", side_effect=AssertionError("Acesso POF local")), patch.object(
            evidencias, "ler_evidencias", side_effect=AssertionError("Acesso à camada analítica de Freire")
        ):
            self.assertEqual(requisitar(ROTA, aplicacao=publicado)[0], 404)
            publico = requisitar("/openapi.json", aplicacao=publicado)[1]
            self.assertNotIn(ROTA, publico["paths"])
            self.assertNotIn("VisaoGeral", publico["components"]["schemas"])
            self.assertNotIn("links", publico["paths"]["/dicionario"]["get"]["responses"]["200"])

    def test_paginacao_filtros_e_resultados_legados(self):
        primeira = requisitar("/pof/aquisicoes", query="limite=1&offset=0")[1]
        segunda = requisitar("/pof/aquisicoes", query="limite=1&offset=1")[1]
        self.assertEqual(primeira["total"], 20130)
        self.assertEqual((len(primeira["dados"]), len(segunda["dados"])), (1, 1))
        self.assertNotEqual(primeira["dados"], segunda["dados"])
        self.assertEqual(requisitar("/pof/aquisicoes", query="limite=1&limite=2")[0], 422)
        self.assertEqual(requisitar("/pof/aquisicoes", query="uf=26&regiao=Sul")[1]["dados"], [])
        self.assertEqual(requisitar("/pof/indicadores")[1]["dados"][0]["despesa_media_mensal_por_uc_rs"], 13.90)
        acervo = requisitar("/preferencias")[1]
        self.assertEqual((acervo["registros"], len(acervo["tabelas"])), (84, 10))
        self.assertEqual(requisitar("/freire/qualidade")[1]["por_estado"], {
            "Conferido no PDF": 44, "Aproximado": 13, "Conflitante": 21, "Indisponível": 6,
        })
