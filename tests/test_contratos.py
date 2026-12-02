import unittest

from app.main import criar_app
from test_api import requisitar


class TesteContratos(unittest.TestCase):
    def test_todas_operacoes_json_tem_esquema_nos_dois_modos(self):
        for modo in ("local", "publico"):
            app = criar_app(modo)
            status, schema = requisitar("/openapi.json", aplicacao=app)
            self.assertEqual(status, 200)
            for caminho, metodos in schema["paths"].items():
                for metodo, operacao in metodos.items():
                    with self.subTest(modo=modo, metodo=metodo, caminho=caminho):
                        self.assertTrue(operacao["responses"]["200"]["content"]["application/json"]["schema"])
            if modo == "local":
                self.assertIn("415", schema["paths"]["/avaliacoes"]["post"]["responses"])
                continue
            status, tabela = requisitar("/pof/publico", aplicacao=app)
            resposta = schema["paths"]["/pof/publico"]["get"]["responses"]["200"]
            self.assertEqual(status, 200)
            self.assertEqual(resposta["content"]["application/json"]["examples"]["revisaoHomologada"]["value"], tabela)
