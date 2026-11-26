import json
import unittest

from app.database import engine
from requisicoes_asgi import requisitar


class ApiV2Test(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(engine.dispose)

    async def consultar(self, caminho, **parametros):
        status, corpo = await requisitar(caminho, **parametros)
        self.assertEqual(status, 200)
        return json.loads(corpo)

    async def test_distribuicoes_e_nutricao_no_recorte(self):
        painel = await self.consultar("/analises/estatisticas", relevancia="Escopo principal")
        self.assertEqual(painel["total_produtos"], 269)
        self.assertEqual(
            {item["valor"]: item["quantidade"] for item in painel["categorias"]["itens"]},
            {"Iogurte": 182, "Iogurte grego": 60, "Sobremesa lactea": 10, "Kefir": 10,
             "Leite fermentado": 7},
        )
        self.assertAlmostEqual(painel["nutricao"]["proteinas_100g"]["media"], 4.1717, places=4)
        nutriente = painel["nutricao"]["acucares_adicionados_100g"]
        self.assertEqual(nutriente["validos"] + nutriente["ausentes"], 269)
        gregos = await self.consultar(
            "/analises/estatisticas/nutricao-por-categoria",
            relevancia="Escopo principal", categoria_final="Iogurte grego",
        )
        grupo, = gregos["nutricao-por-categoria"]
        self.assertEqual(gregos["total_produtos"], 60)
        self.assertEqual(grupo["nutrientes"]["proteinas_100g"]["unidade"], "g/100 g")

    async def test_recorte_vazio_preserva_ausencia(self):
        painel = await self.consultar("/analises/estatisticas", categoria_final="%")
        self.assertEqual(painel["total_produtos"], 0)
        self.assertIsNone(painel["nutricao"]["proteinas_100g"]["media"])
        self.assertIsNone(painel["completude-detalhada"]["campos"]["nome"]["percentual"])
        self.assertEqual(painel["categorias"]["itens"], [])

    async def test_frequencias_e_inconsistencias(self):
        painel = await self.consultar("/analises/estatisticas")
        sabores = painel["sabores"]
        self.assertEqual(sabores["validos"] + sabores["ausentes"], 298)
        morango = next(item for item in sabores["itens"] if item["valor"].casefold() == "morango")
        self.assertEqual(morango["quantidade"], 48)
        self.assertEqual(painel["inconsistencias"]["valores_sinalizados"], 6)
        self.assertEqual(len(painel["completude-detalhada"]["campos"]), 90)
        self.assertEqual(
            {item["codigo_barras"] for item in painel["inconsistencias"]["itens"]},
            {"7898061708538", "7891000305812", "7896625211142",
             "7622201684525", "7891000329665", "7891025123361"},
        )
        for alerta in painel["inconsistencias"]["itens"]:
            produto = await self.consultar(f"/produtos/{alerta['id']}")
            self.assertIsNone(produto[alerta["campo"]])
            self.assertEqual(produto[alerta["campo"] + "_original"], alerta["valor_original"])

    async def test_correcao_e_medias_da_base_padrao(self):
        for codigo, campo, valor, valido, media in (
            ("7898571520552", "calcio_100g", 0.080, 159, 0.1488018297657865),
            ("7891000244265", "sodio_100g", 0.049, 216, 0.07987791265039125),
        ):
            produto = await self.consultar(f"/produtos/codigo/{codigo}")
            self.assertEqual(produto[campo], valor)
            self.assertEqual(produto["versao_base"], "2.1")
            metrica = await self.consultar("/analises/estatisticas/nutricao")
            self.assertEqual(metrica["nutricao"][campo]["validos"], valido)
            self.assertAlmostEqual(metrica["nutricao"][campo]["media"], media)

    async def test_catalogo_de_fontes(self):
        fontes = await self.consultar("/fontes")
        self.assertEqual(
            [fonte["nome"] for fonte in fontes if fonte["situacao"] == "Integrada"],
            ["Open Food Facts"],
        )

    async def test_endpoints_existentes_e_dashboard(self):
        inicio = await self.consultar("/")
        self.assertEqual(inicio["versao"], "2.2.0")
        self.assertEqual(inicio["versao_dados"], "2.1")
        self.assertEqual(inicio["versoes_dados"], ["2.1"])
        for secao in ("resumo", "marcas", "ingredientes", "completude"):
            self.assertTrue(await self.consultar(f"/analises/{secao}"))
        for caminho, trecho in (
            (inicio["dashboard"], b'id="versao-dados"'),
            ("/dashboard/painel.js", b"function detalhar"),
            ("/dashboard/painel.css", b".indicadores"),
        ):
            status, corpo = await requisitar(caminho)
            self.assertEqual(status, 200)
            self.assertIn(trecho, corpo)
