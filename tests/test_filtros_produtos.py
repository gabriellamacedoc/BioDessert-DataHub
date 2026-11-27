import json
import sqlite3
import unittest
from contextlib import closing

from app.database import CAMINHO_BANCO, engine
from requisicoes_asgi import requisitar


class FiltrosProdutosTest(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(engine.dispose)
        with closing(sqlite3.connect(f"{CAMINHO_BANCO.as_uri()}?mode=ro", uri=True)) as banco:
            banco.row_factory = sqlite3.Row
            cls.produtos = [
                dict(registro)
                for registro in banco.execute("SELECT * FROM produtos ORDER BY id")
            ]

    async def consultar(self, caminho="/produtos/", **parametros):
        status, corpo = await requisitar(caminho, **parametros)
        return status, json.loads(corpo)

    async def conferir_lista(self, esperado, **parametros):
        status, produtos = await self.consultar(**parametros)
        self.assertEqual(status, 200)
        self.assertEqual(
            [produto["id"] for produto in produtos],
            [produto["id"] for produto in esperado],
        )
        return produtos

    async def test_base_completa(self):
        produtos = await self.conferir_lista(self.produtos, limite=1000)
        self.assertEqual(len(produtos), 298)
        self.assertTrue(all(len(produto) == 91 for produto in produtos))
        self.assertEqual(len({produto["codigo_barras"] for produto in produtos}), 298)

    async def test_filtros_individuais(self):
        casos = [
            ({"relevancia": "Escopo principal"}, "relevancia_pesquisa",
             lambda valor: valor == "Escopo principal", 269),
            ({"categoria_final": "iogurte grego"}, "categoria_final",
             lambda valor: valor == "Iogurte grego", 60),
            ({"sabor": "MORANGO"}, "sabores_padronizados",
             lambda valor: "morango" in valor.casefold(), 48),
            ({"proteina_min": 10}, "proteinas_100g", lambda valor: valor >= 10, 16),
            ({"acucar_max": 5}, "acucares_100g", lambda valor: valor <= 5, 91),
            ({"microrganismo": "Bifidobacterium"}, "microrganismos_identificados",
             lambda valor: "bifidobacterium" in valor.casefold(), 6),
            ({"prebiotico": "inulina"}, "ingredientes_potencial_prebiotico",
             lambda valor: "inulina" in valor.casefold(), 2),
        ]
        for parametros, campo, corresponde, quantidade in casos:
            with self.subTest(parametros=parametros):
                esperado = [
                    produto for produto in self.produtos
                    if produto[campo] is not None and corresponde(produto[campo])
                ]
                produtos = await self.conferir_lista(esperado, limite=1000, **parametros)
                self.assertEqual(len(produtos), quantidade)
                self.assertTrue(all(
                    produto[campo] is not None and corresponde(produto[campo])
                    for produto in produtos
                ))

    async def test_filtros_combinados(self):
        esperado = [
            produto for produto in self.produtos
            if produto["categoria_final"] == "Iogurte grego"
            and "morango" in (produto["sabores_padronizados"] or "").casefold()
            and produto["proteinas_100g"] is not None
            and produto["proteinas_100g"] >= 5
            and produto["acucares_100g"] is not None
            and produto["acucares_100g"] <= 8
        ]
        produtos = await self.conferir_lista(
            esperado, categoria_final="Iogurte grego", sabor="morango",
            proteina_min=5, acucar_max=8,
        )
        self.assertEqual(len(produtos), 1)
        self.assertEqual(produtos[0], esperado[0])

    async def test_filtros_adicionais(self):
        # SQLite LIKE ignora maiúsculas e minúsculas para caracteres ASCII.
        ascii_minusculas = str.maketrans(
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"
        )
        produtos_status = []
        for produto in self.produtos:
            registro = produto.copy()
            if any(registro[f"{campo}_original"] is not None and registro[campo] is None
                   for campo in ("calcio_100g", "sodio_100g", "acucares_adicionados_100g")):
                registro["status_validacao_nutricional"] = "Revisao necessaria"
            produtos_status.append(registro)

        for parametro, campo in (
            ("nome", "nome"),
            ("marca", "marca_padronizada"),
            ("categoria", "categoria"),
            ("ingrediente", "ingredientes"),
            ("textura", "textura_mencionada"),
            ("adocante", "tipos_adocantes"),
            ("qualidade", "qualidade_registro"),
            ("validacao", "status_validacao_nutricional"),
        ):
            with self.subTest(parametro=parametro):
                base = produtos_status if parametro == "validacao" else self.produtos
                valor = next(produto[campo] for produto in base if produto[campo])
                if parametro in ("qualidade", "validacao"):
                    esperado = [
                        produto for produto in base if produto[campo] == valor
                    ]
                else:
                    valor = valor.split()[0].translate(ascii_minusculas)
                    esperado = [
                        produto for produto in self.produtos
                        if valor in (produto[campo] or "").translate(ascii_minusculas)
                    ]
                await self.conferir_lista(esperado, limite=1000, **{parametro: valor})

        for parametro, campo, valor, corresponde in (
            ("acucar_adicionado_max", "acucares_adicionados_100g", 5, lambda x: x <= 5),
            ("gordura_max", "gorduras_100g", 2, lambda x: x <= 2),
            ("calorias_max", "energia_kcal_100g", 80, lambda x: x <= 80),
            ("fibra_min", "fibras_100g", 1, lambda x: x >= 1),
            ("completude_min", "completude", 90, lambda x: x >= 90),
        ):
            with self.subTest(parametro=parametro):
                esperado = [
                    produto for produto in self.produtos
                    if produto[campo] is not None and corresponde(produto[campo])
                ]
                await self.conferir_lista(esperado, limite=1000, **{parametro: valor})

    async def test_paginacao(self):
        await self.conferir_lista(self.produtos[:100])
        await self.conferir_lista(self.produtos[:10], limite=10)
        await self.conferir_lista(self.produtos[10:20], limite=10, offset=10)
        await self.conferir_lista([], limite=10, offset=len(self.produtos))
        gregos = [
            produto for produto in self.produtos
            if produto["categoria_final"] == "Iogurte grego"
        ]
        await self.conferir_lista(
            gregos[10:20], categoria_final="Iogurte grego", limite=10, offset=10
        )

    async def test_consulta_individual(self):
        esperado = next(
            produto for produto in self.produtos if produto["codigo_barras"].startswith("0")
        )
        self.assertEqual(await self.consultar(f"/produtos/{esperado['id']}"), (200, esperado))
        codigo = esperado["codigo_barras"]
        self.assertEqual(await self.consultar(f"/produtos/codigo/{codigo}"), (200, esperado))
        for caminho in (
            f"/produtos/{self.produtos[-1]['id'] + 1}",
            "/produtos/codigo/00000000000000000000",
        ):
            with self.subTest(caminho=caminho):
                status, _ = await self.consultar(caminho)
                self.assertEqual(status, 404)

    async def test_parametros_invalidos(self):
        for parametros in (
            {"proteina_min": -1}, {"acucar_max": "texto"}, {"completude_min": -1},
            {"completude_min": 101}, {"limite": 0}, {"limite": 1001},
            {"offset": -1}, {"sem_lactose": "talvez"}, {"alegacao_probiotica": "talvez"},
        ):
            with self.subTest(parametros=parametros):
                status, resposta = await self.consultar(**parametros)
                self.assertEqual(status, 422)
                self.assertIn(["query", next(iter(parametros))], [
                    erro["loc"] for erro in resposta["detail"]
                ])
        status, _ = await self.consultar("/produtos/id-invalido")
        self.assertEqual(status, 422)

    async def test_mencoes_no_rotulo_e_valores_ausentes(self):
        casos = [
            ("sem_lactose", "Menção identificada", "Não identificada", (24, 269, 5)),
            ("alegacao_probiotica", "Mencao identificada", "Nao identificada", (0, 294, 4)),
        ]
        for campo, positiva, negativa, quantidades in casos:
            with self.subTest(campo=campo):
                grupos = [
                    [produto for produto in self.produtos if produto[campo] == valor]
                    for valor in (positiva, negativa, None)
                ]
                self.assertEqual(tuple(map(len, grupos)), quantidades)
                for valor, esperado in zip(("true", "false"), grupos[:2]):
                    produtos = await self.conferir_lista(
                        esperado, limite=1000, **{campo: valor}
                    )
                    self.assertTrue(all(produto[campo] is not None for produto in produtos))

        self.assertTrue(any(produto["acucares_100g"] is None for produto in self.produtos))
        esperado = [produto for produto in self.produtos if produto["acucares_100g"] == 0]
        await self.conferir_lista(esperado, acucar_max=0, limite=1000)
