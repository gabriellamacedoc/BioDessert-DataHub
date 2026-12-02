import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlencode

from app.main import criar_app
from app.services import evidencias as fonte
from test_api import requisitar

ROTAS = {
    "resumo", "evidencias", "sabores", "ingredientes-funcionais", "motivacoes", "barreiras",
    "habitos", "perfil-demografico", "classes-tematicas", "qualidade", "aplicacoes", "indicadores",
}
ESTADOS = {"Conferido no PDF": 44, "Aproximado": 13, "Conflitante": 21, "Indisponível": 6}


class TesteFreire(unittest.TestCase):
    def consultar(self, caminho, **filtros):
        status, corpo = requisitar("/freire/" + caminho, query=urlencode(filtros))
        self.assertEqual(status, 200)
        return corpo

    def test_preserva_os_84_registros_e_legacy(self):
        originais = fonte.ler_evidencias()
        status, legado = requisitar("/preferencias")
        self.assertEqual(status, 200)
        self.assertEqual(legado, {"fonte": fonte.FONTE, "registros": 84, "tabelas": originais})
        resumo = self.consultar("resumo")
        self.assertEqual((resumo["tabelas_originais"], resumo["registros_originais"]), (10, 84))
        self.assertEqual(resumo["amostra_analitica"], 177)
        self.assertEqual(resumo["por_estado"], ESTADOS)
        fichas = self.consultar("evidencias")["evidencias"]
        chaves = {f"freire:{tabela}:{linha['id']}": linha
                  for tabela, linhas in originais.items() for linha in linhas}
        self.assertEqual(len(fichas), 84)
        self.assertEqual({f["id"] for f in fichas}, chaves.keys())
        self.assertEqual(Counter(f["estado_validacao"] for f in fichas), ESTADOS)
        for ficha in fichas:
            linha = chaves[ficha["id"]]
            self.assertEqual(ficha["origem"]["doi"], linha["doi"])
            self.assertEqual(ficha["origem"]["pagina"], linha.get("pagina"))
            self.assertEqual(ficha["origem"]["metodo_extracao"], linha.get("metodo_extracao"))
            self.assertEqual(ficha["origem"]["referencia_artigo"], linha.get("tabela_figura", linha.get("referencia")))
            for novo, antigo in (
                ("valor_exato", "frequencia_absoluta"), ("valor_aproximado", "frequencia_aproximada"),
                ("margem_editorial", "incerteza_aproximada"), ("percentual_publicado", "percentual"),
                ("unidade_original", "unidade"), ("denominador", "denominador"),
                ("estado_validacao", "status_validacao"),
            ):
                self.assertEqual(ficha[novo], linha.get(antigo))
            self.assertEqual(ficha["origem_denominador"] is None, linha.get("denominador") is None)

    def test_sabores_mencoes_ordenacao_e_denominadores(self):
        fichas = self.consultar("sabores", ordem="frequencia_desc")["evidencias"]
        self.assertEqual([(f["variavel"], f["valor_exato"]) for f in fichas], [
            ("Morango", 50), ("Frutas vermelhas", 42), ("Baunilha", 13), ("Natural", 12),
            ("Maracujá", 10), ("Coco", 9), ("Abacaxi", 6), ("Pistache", 5), ("Amora", 5), ("Mel", 5),
        ])
        self.assertTrue(all(f["tipo_medida"] == "contagem_de_mencoes" for f in fichas))
        for f in fichas:
            self.assertIsNone(f["denominador"])
            self.assertIsNone(f["origem_denominador"])
            self.assertIsNone(f["percentual_publicado"])
        crescente = self.consultar("sabores", ordem="frequencia_asc")["evidencias"]
        self.assertEqual([f["valor_exato"] for f in crescente], sorted(f["valor_exato"] for f in fichas))

    def test_ingredientes_motivos_barreiras_e_corpus(self):
        ingredientes = self.consultar("ingredientes-funcionais")["evidencias"]
        self.assertEqual([(f["valor_exato"], f["valor_aproximado"]) for f in ingredientes],
                         [(75, None), (49, None), (25, None), (None, 16), (None, 11)])
        self.assertEqual(ingredientes[3]["margem_editorial"], 2)
        self.assertEqual(ingredientes[3]["origem"]["suporte"], "figura")
        self.assertEqual(ingredientes[0]["tipo_medida"], "contagem_de_selecoes")
        self.assertEqual(ingredientes[0]["unidade_original"], "menções")
        motivos = self.consultar("motivacoes")["evidencias"]
        self.assertEqual([f["valor_aproximado"] for f in motivos], [90, 18, 19, 23, 11, 8, None, None, None])
        self.assertEqual(motivos[0]["origem"]["suporte"], "texto_aproximado")
        self.assertIsNone(motivos[0]["margem_editorial"])
        self.assertTrue(all(f["estado_validacao"] == "Indisponível" for f in motivos[6:]))
        barreiras = self.consultar("barreiras")
        self.assertEqual([f["valor_aproximado"] for f in barreiras["evidencias"]], [71, 36, 25, 19, 8, None])
        self.assertIn("O texto identifica preço", barreiras["destaques"][0]["fundamento"])
        classes = self.consultar("classes-tematicas")["evidencias"]
        self.assertEqual([f["percentual_publicado"] for f in classes], [16.1, 12.9, 9.7, 12.9, 9.7, 12.9, 12.9, 12.9])
        self.assertTrue(all(f["tipo_medida"] == "percentual_do_corpus_textual" and
                            f["denominador"] is None and f["classe"] for f in classes))

    def test_conflitos_e_grupos_preservados(self):
        dados = self.consultar("qualidade")
        self.assertEqual(dados["por_estado"], ESTADOS)
        self.assertEqual(len(dados["registros_conflitantes"]), 21)
        fichas = {f["id"]: f for f in dados["registros_conflitantes"]}
        escolaridade, habitos = dados["conflitos"]
        self.assertEqual([len(v["evidencias"]) for v in escolaridade["versoes"]], [6, 6])
        self.assertEqual([[fichas[i]["origem"]["pagina"] for i in v["evidencias"]]
                          for v in escolaridade["versoes"]], [[9] * 6, [10] * 6])
        self.assertEqual([[fichas[i]["valor_exato"] for i in v["evidencias"]]
                          for v in habitos["versoes"]], [[107, 38, 32], [31, 38, 107]])
        self.assertEqual([[fichas[i]["denominador"] for i in v["evidencias"]]
                          for v in habitos["versoes"]], [[177] * 3, [None] * 3])
        perfil = self.consultar("perfil-demografico")
        self.assertEqual({g["categoria"] for g in perfil["grupos"]},
                         {"Gênero", "Estado civil", "Faixa etária", "Região", "Escolaridade"})
        self.assertEqual(len(perfil["grupos"]), 6)
        self.assertEqual(len(self.consultar("habitos")["grupos"]), 2)

    def test_dimensoes_transversais_filtragem_e_referencias(self):
        todos = {f["id"]: f for f in self.consultar("evidencias")["evidencias"]}
        sensoriais = self.consultar("evidencias", dimensao="caracteristicas_sensoriais")
        self.assertEqual(sensoriais["total"], 12)
        for ficha in sensoriais["evidencias"]:
            self.assertEqual(ficha, todos[ficha["id"]])
        percepcoes = self.consultar("evidencias", dimensao="necessidades_e_percepcoes",
                                   tipo_medida="percentual_do_corpus_textual",
                                   estado_validacao="Conferido no PDF")
        self.assertEqual(percepcoes["total"], 8)
        indisponiveis = self.consultar("evidencias", estado_validacao="Indisponível")
        self.assertEqual(indisponiveis["total"], 6)
        sinteses = self.consultar("evidencias", dimensao="evidencias_qualitativas")
        self.assertEqual(sinteses["total"], 4)
        self.assertTrue(all(f["evidencias_relacionadas"] and
                            set(f["evidencias_relacionadas"]) <= todos.keys() for f in sinteses["evidencias"]))
        for query in ("dimensao=ausente", "tipo_medida=foo", "estado_validacao=foo", "extra=1",
                      "dimensao=estudo&dimensao=estudo"):
            self.assertEqual(requisitar("/freire/evidencias", query=query)[0], 422)

    def test_aplicacoes_e_catalogo_derivado(self):
        resposta = self.consultar("aplicacoes")
        self.assertEqual(len(resposta["aplicacoes"]), 8)
        ids = {f["id"] for f in resposta["evidencias"]}
        self.assertEqual(len(ids), len(resposta["evidencias"]))
        for aplicacao in resposta["aplicacoes"]:
            self.assertTrue(set(aplicacao["evidencias"]) <= ids)
            for campo in ("resultado_observado", "hipotese_a_testar", "limitacao", "informacao_adicional"):
                self.assertTrue(aplicacao[campo])
        indicadores = self.consultar("indicadores")
        self.assertEqual(indicadores["pares_tabela_campo_originais"], 255)
        status, catalogo = requisitar("/dicionario", query="base=freire")
        self.assertEqual(status, 200)
        self.assertEqual(catalogo["resumo"]["campos"], indicadores["campos_originais_freire"])
        chaves = {(v["tabela"], v["nome_tecnico"]) for v in catalogo["variaveis"]}
        vinculos = [f["catalogo"] for f in self.consultar("evidencias")["evidencias"]]
        for indicador in indicadores["indicadores_derivados"]:
            self.assertEqual(indicador["natureza"], "derivado")
            vinculos.extend(indicador["catalogo"])
        for vinculo in vinculos:
            self.assertTrue({(vinculo["tabela"], campo) for campo in vinculo["campos"]} <= chaves)

    def test_swagger_e_acesso_publico(self):
        publico = criar_app("publico")
        with patch("app.freire.rotas.ler_evidencias", side_effect=AssertionError("Leitura indevida")):
            for rota in ROTAS:
                self.assertEqual(requisitar("/freire/" + rota, aplicacao=publico)[0], 404)
        self.assertEqual(requisitar("/preferencias", aplicacao=publico)[0], 200)
        caminhos_publicos = requisitar("/openapi.json", aplicacao=publico)[1]["paths"]
        self.assertFalse(any(p.startswith("/freire/") for p in caminhos_publicos))
        caminhos = requisitar("/openapi.json")[1]["paths"]
        self.assertEqual({p for p in caminhos if p.startswith("/freire/")}, {"/freire/" + r for r in ROTAS})
        for rota in ROTAS:
            schema = caminhos["/freire/" + rota]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
            self.assertTrue(schema["$ref"].startswith("#/components/schemas/"))

    def test_banco_ausente_e_catalogo_estatico(self):
        with TemporaryDirectory() as pasta, patch.object(fonte, "BANCO", Path(pasta) / "ausente.db"):
            self.assertEqual(requisitar("/freire/evidencias")[0], 503)
            self.assertEqual(requisitar("/freire/resumo")[0], 503)
            self.assertEqual(requisitar("/freire/indicadores")[0], 200)
