import asyncio
import json
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

from app.main import criar_app
from app.services import pof

app = criar_app("local")


def requisitar(path, method="GET", data=None, query="", raw=False, aplicacao=app, com_headers=False):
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
    asyncio.run(aplicacao(scope, receive, send))
    status = mensagens[0]["status"]
    body = b"".join(msg.get("body", b"") for msg in mensagens)
    resposta = status, body if raw else json.loads(body)
    if com_headers:
        return (*resposta, dict(mensagens[0]["headers"]))
    return resposta


class TesteAPI(unittest.TestCase):
    def test_documentacao_e_dashboard(self):
        for path in ("/", "/docs", "/redoc", "/static/site.js", "/static/style.css"):
            with self.subTest(path=path):
                status, body = requisitar(path, raw=True)
                self.assertEqual(status, 200)
                self.assertTrue(body)
        status, schema = requisitar("/openapi.json")
        self.assertEqual(status, 200)
        self.assertEqual(schema["info"]["version"], "3.1.0")
        self.assertEqual({rota for rota in schema["paths"] if not rota.startswith(("/freire/", "/kowalska/", "/fcq/", "/pof/analitica/", "/frente-c/", "/amazon/"))}, {
            "/fontes", "/preferencias", "/avaliacoes", "/pof/opcoes", "/pof/aquisicoes",
            "/pof/classificacao-incerta", "/pof/metadados", "/pof/perfil",
            "/pof/painel", "/pof/{indicador}", "/dicionario",
        })

    def test_fontes_e_metadados(self):
        status, fontes = requisitar("/fontes")
        self.assertEqual(status, 200)
        self.assertEqual({base["id"] for base in fontes["bases"]}, {"pof", "freire"})
        self.assertEqual(sum(v["base"] == "freire" for v in fontes["variaveis"]), 188)
        status, meta = requisitar("/pof/metadados")
        self.assertEqual(status, 200)
        self.assertEqual(len(meta["originais"]), 8)
        self.assertEqual(meta["validacao"]["aquisicoes"]["codigos"], 74)
        self.assertTrue(meta["variaveis"])

    def test_preferencias(self):
        status, data = requisitar("/preferencias")
        self.assertEqual(status, 200)
        self.assertEqual(data["registros"], 84)
        self.assertEqual(len(data["tabelas"]), 10)

    def test_aquisicoes_e_incertas(self):
        for path, total in (("/pof/aquisicoes", 20130), ("/pof/classificacao-incerta", 636)):
            with self.subTest(path=path):
                status, data = requisitar(path, query="limite=1")
                self.assertEqual(status, 200)
                self.assertEqual(data["total"], total)
                self.assertEqual(len(data["dados"]), 1)
                item = data["dados"][0]
                self.assertNotIn("cod_informante", item)
                self.assertNotIn("cod_upa", item)
                self.assertEqual(requisitar(path, query="limite=101")[0], 422)
                paginado = requisitar(path, query="limite=1&offset=1")[1]
                self.assertNotEqual(paginado["dados"][0]["id"], item["id"])
        status, data = requisitar("/pof/aquisicoes", query="uf=26&situacao=2&limite=100")
        self.assertEqual(status, 200)
        self.assertGreater(data["total"], 0)
        self.assertTrue(all(r["uf"] == "26" and r["situacao"] == "2" for r in data["dados"]))

    def test_painel_e_dimensoes(self):
        status, options = requisitar("/pof/opcoes")
        self.assertEqual(status, 200)
        self.assertEqual(len(options["categorias"]), 6)
        status, painel = requisitar("/pof/painel")
        self.assertEqual(status, 200)
        self.assertEqual(painel["dados"]["indicadores"][0]["registros_amostrais"], 20130)
        for indicador in pof.DIMENSOES:
            with self.subTest(indicador=indicador):
                status, resposta = requisitar("/pof/" + indicador)
                self.assertEqual(status, 200)
                self.assertEqual(sum(r["registros_amostrais"] for r in resposta["dados"]), 20130)
        self.assertEqual(requisitar("/pof/indicadores", query="forma=13")[0], 422)
        self.assertEqual(requisitar("/pof/indicadores", query="uf=26&regiao=Sul")[1]["dados"], [])

    def test_perfil_e_media_ponderada(self):
        status, perfil = requisitar("/pof/perfil")
        self.assertEqual(status, 200)
        self.assertEqual(perfil["dados"]["unidades_com_registro"], 13013)
        status, total = requisitar("/pof/indicadores")
        total = total["dados"][0]
        self.assertEqual(status, 200)
        self.assertEqual(total["ucs_amostrais_dominio"], 77292)
        with pof.conectar() as db:
            custo = db.execute("""
                SELECT sum(a.valor_deflacionado_centavos * a.fator_anualizacao * d.peso_final) / 1200
                FROM aquisicoes a JOIN domicilios d USING (cod_upa,num_dom)
            """).fetchone()[0]
            pesos = db.execute("""
                SELECT sum(d.peso_final) FROM unidades_consumo u
                JOIN domicilios d USING (cod_upa,num_dom)
            """).fetchone()[0]
        self.assertAlmostEqual(total["despesa_mensal_expandida_rs"], round(custo, 2), places=2)
        self.assertEqual(total["despesa_media_mensal_por_uc_rs"], round(custo/pesos, 2))

    def test_pof_indisponivel_preserva_freire(self):
        with TemporaryDirectory() as tmp, patch.dict("os.environ", {
            "BIODESSERT_POF_DB_PATH": str(Path(tmp) / "faltante.sqlite3")
        }):
            self.assertEqual(requisitar("/pof/aquisicoes")[0], 503)
            self.assertEqual(requisitar("/preferencias")[0], 200)

    def test_avaliacoes_em_memoria(self):
        trecho = "MARCADOR-DE-TESTE"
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
