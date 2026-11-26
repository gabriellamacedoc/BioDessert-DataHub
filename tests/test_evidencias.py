import json
import sqlite3
import unittest
from contextlib import closing

from app.database import engine
from app.services.evidencias import BANCO, SECOES, ler_evidencias
from requisicoes_asgi import requisitar


class EvidenciasTest(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(engine.dispose)

    async def consultar(self, caminho, esperado=200, **params):
        status, corpo = await requisitar(caminho, **params)
        self.assertEqual(status, esperado)
        return json.loads(corpo)

    async def test_estudo_e_secoes(self):
        estudo = await self.consultar("/evidencias/estudos/1")
        self.assertEqual(estudo["amostra"], 177)
        self.assertEqual(estudo["respostas_iniciais"] - estudo["excluidas"], estudo["amostra"])
        self.assertEqual((await self.consultar("/evidencias/estudos"))[0], estudo)
        await self.consultar("/evidencias/estudos/999", 404)
        resumo = await self.consultar("/evidencias/resumo")
        for secao in SECOES:
            self.assertEqual(await self.consultar(f"/evidencias/{secao}"), resumo["secoes"][secao])

    async def test_comparacoes_com_escopo_principal(self):
        sabores = await self.consultar("/analises/comparacao-sabores")
        recorte = await self.consultar("/analises/estatisticas", relevancia="Escopo principal")
        self.assertEqual(sabores["total_produtos"], 269)
        self.assertEqual(sabores["catalogo"], recorte["sabores"]["itens"])
        morango = next(i for i in sabores["itens"] if i["variavel"] == "Morango")
        self.assertEqual(morango["frequencia_absoluta"], 50)
        self.assertEqual(morango["produtos_com_sabor_identificado"], 46)
        ingredientes = await self.consultar("/analises/comparacao-ingredientes")
        self.assertEqual(ingredientes["catalogo"]["microrganismos_identificados"], recorte["microrganismos"])
        self.assertEqual(ingredientes["catalogo"]["alegacoes_probioticas"], recorte["alegacoes"]["alegacao_probiotica"])
        self.assertIsNone(ingredientes["preferencias"][-1]["frequencia_absoluta"])

    async def test_unidades_proveniencia_e_integridade(self):
        dados = ler_evidencias()
        self.assertEqual(len(dados["classes_tematicas"]), 8)
        for linha in dados["classes_tematicas"]:
            self.assertEqual(linha["unidade"], "% do corpus textual")
            self.assertIsNone(linha["denominador"])
        self.assertEqual([i["pagina"] for i in dados["habitos_consumo"]], [2] * 3 + [9] * 3)
        self.assertTrue(all(i["status_validacao"] == "Conflitante" for i in dados["habitos_consumo"]))
        self.assertTrue(all(i["status_validacao"] == "Conferido no PDF" for i in dados["preferencias_sabores"]))
        with closing(sqlite3.connect(f"{BANCO.as_uri()}?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    async def test_arquivos_do_dashboard(self):
        status, corpo = await requisitar("/dashboard/")
        self.assertEqual(status, 200)
        self.assertIn("Consumidores e Evidências Científicas".encode(), corpo)
        status, corpo = await requisitar("/dashboard/evidencias.js")
        self.assertEqual(status, 200)
        self.assertIn(b"/analises/comparacao-sabores", corpo)

    async def test_frequencias_conflitantes_preservadas(self):
        linhas = await self.consultar("/evidencias/habitos")
        por_pagina = {pagina: [l for l in linhas if l["pagina"] == pagina] for pagina in (2, 9)}
        self.assertEqual([l["frequencia_absoluta"] for l in por_pagina[2]], [107, 38, 32])
        self.assertEqual([l["frequencia_absoluta"] for l in por_pagina[9]], [31, 38, 107])
        self.assertEqual([l["percentual"] for l in por_pagina[9]], [17.4, 21.3, 60.1])
        self.assertTrue(all(l["percentual"] is None for l in por_pagina[2]))
        self.assertTrue(all(l["denominador"] is None for l in por_pagina[9]))

    async def test_demografia_distingue_texto_e_figura(self):
        linhas = await self.consultar("/evidencias/demografia")
        texto = [l for l in linhas if l["pagina"] == 9]
        for categoria in ("Gênero", "Estado civil", "Faixa etária", "Região", "Escolaridade"):
            grupo = [l for l in texto if l["categoria"] == categoria]
            self.assertEqual(sum(l["frequencia_absoluta"] for l in grupo), 176)
            self.assertTrue(all(l["denominador"] is None for l in grupo))
        escolaridade = [l for l in linhas if l["categoria"] == "Escolaridade"]
        self.assertEqual(len(escolaridade), 12)
        self.assertTrue(all(l["status_validacao"] == "Conflitante" for l in escolaridade))
        figura = [l for l in escolaridade if l["pagina"] == 10]
        self.assertEqual([l["frequencia_aproximada"] for l in figura], [67, 27, 52, 13, 15, 2])
        self.assertTrue(all(l["frequencia_absoluta"] is None for l in figura))

    async def test_precisao_e_disponibilidade(self):
        ingredientes = await self.consultar("/evidencias/ingredientes-funcionais")
        self.assertEqual([l["frequencia_absoluta"] for l in ingredientes], [75, 49, 25, None, None])
        self.assertEqual([l["frequencia_aproximada"] for l in ingredientes[-2:]], [16, 11])
        motivos = await self.consultar("/evidencias/motivacoes")
        self.assertEqual(motivos[0]["frequencia_aproximada"], 90)
        self.assertIsNone(motivos[0]["frequencia_absoluta"])
        self.assertIsNone(motivos[0]["incerteza_aproximada"])
        fontes = await self.consultar("/fontes")
        freire = next(fonte for fonte in fontes if fonte["nome"] == "Freire et al. (2026)")
        self.assertIn("p. 11", freire["disponibilidade_dados"])
        self.assertFalse(freire["microdados_integrados"])

    async def test_classes_e_sabores_conferidos(self):
        classes = await self.consultar("/evidencias/classes-tematicas")
        self.assertEqual([l["percentual"] for l in classes], [16.1, 12.9, 9.7, 12.9, 9.7, 12.9, 12.9, 12.9])
        for linha in classes:
            for campo in ("descricao", "termos_associados", "necessidades",
                          "preferencias", "motivacoes", "implicacoes_produto"):
                self.assertTrue(linha[campo])
        sabores = await self.consultar("/evidencias/sabores")
        self.assertEqual([l["frequencia_absoluta"] for l in sabores], [50, 42, 13, 12, 10, 9, 6, 5, 5, 5])
        self.assertTrue(all(l["pagina"] == 7 and l["tabela_figura"] == "Tabela 2" for l in sabores))
