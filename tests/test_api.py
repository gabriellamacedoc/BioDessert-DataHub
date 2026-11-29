import asyncio
import json
import unittest
from unittest.mock import patch

from faker import Faker

from app.consulta import transporte
from app.main import app


def requisitar(path, method="GET", data=None, query=""):
    mensagens = []
    entrada = json.dumps(data).encode() if data is not None else b""

    async def receive():
        return {"type": "http.request", "body": entrada, "more_body": False}

    async def send(msg):
        mensagens.append(msg)

    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"},
             "http_version": "1.1", "method": method, "scheme": "http",
             "path": path, "raw_path": path.encode(), "query_string": query.encode(),
             "root_path": "", "headers": [(b"content-type", b"application/json")],
             "server": ("localhost", 8006), "client": ("127.0.0.1", 1000)}
    asyncio.run(app(scope, receive, send))
    status = mensagens[0]["status"]
    return status, json.loads(b"".join(msg.get("body", b"") for msg in mensagens))


class TesteAPI(unittest.TestCase):
    def test_escopo_swagger(self):
        status, schema = requisitar("/openapi.json")
        self.assertEqual(status, 200)
        self.assertEqual({op["tags"][0] for rota in schema["paths"].values() for op in rota.values()},
                         {"Produtos", "Ingredientes e composição", "Preferências dos consumidores",
                          "Avaliações", "Fontes"})
        self.assertEqual(len(schema["paths"]), 9)

    def test_dicionario_restrito(self):
        status, fontes = requisitar("/fontes")
        self.assertEqual(status, 200)
        self.assertEqual({base["id"] for base in fontes["bases"]}, {"of", "freire"})
        self.assertEqual(sum(v["base"] == "of" for v in fontes["variaveis"]), 91)
        self.assertEqual(sum(v["base"] == "freire" for v in fontes["variaveis"]), 188)

    def test_off_independente(self):
        with patch("app.database.CAMINHO_BANCO") as caminho, patch.object(transporte, "consultar") as consultar:
            caminho.is_file.return_value = False
            consultar.return_value = {"products": [{"code": "0000000123", "product_name": "Produto sintético"}], "count": 1}
            self.assertEqual(requisitar("/produtos/")[0], 503)
            status, data = requisitar("/produtos/open-food-facts", query="limite=1")
            self.assertEqual(status, 200)
            self.assertEqual(data["dados"][0]["codigo_barras"], "0000000123")
            self.assertEqual(data["origem"], "externa")
            self.assertEqual(data["estado"], "ok")

    def test_off_indisponivel(self):
        with patch.object(transporte, "consultar", side_effect=transporte.FalhaFonte("Fonte sem resposta")):
            status, data = requisitar("/produtos/open-food-facts")
        self.assertEqual(status, 200)
        self.assertEqual(data["estado"], "indisponivel")
        self.assertEqual(data["dados"], [])

    def test_avaliacoes_faker(self):
        fake = Faker("pt_BR")
        fake.seed_instance(298)
        trecho = fake.uuid4()
        status, data = requisitar("/avaliacoes", "POST", {
            "autorizacao": True, "natureza": "sintetico",
            "textos": [f"Exemplo fictício {trecho} sabor sabor e textura.", "Exemplo fictício de preço."],
        })
        self.assertEqual(status, 200)
        self.assertEqual(data["origem"], "sintetico")
        self.assertNotIn(trecho, json.dumps(data))
        sabor = next(item for item in data["dados"] if item["aspecto"] == "sabor")
        self.assertEqual((sabor["avaliacoes_com_mencao"], sabor["ocorrencias_lexicais"], sabor["denominador"]), (1, 2, 2))

    def test_autorizacao_e_erro_sem_texto(self):
        texto = "Exemplo fictício de entrada privada"
        status, data = requisitar("/avaliacoes", "POST", {
            "autorizacao": False, "natureza": "autorizado", "textos": [texto],
        })
        self.assertEqual(status, 422)
        self.assertNotIn(texto, json.dumps(data))


if __name__ == "__main__":
    unittest.main()
