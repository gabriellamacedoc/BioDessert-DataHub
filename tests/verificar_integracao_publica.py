"""Valida a API pública por HTTP a partir de uma máquina consumidora."""

import argparse
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ROTAS_PUBLICAS = {"/pof/publico", "/pof/metadados", "/preferencias", "/fontes", "/dicionario"}


def verificar(base, origem=None):
    def consultar(caminho, status=200, metodo="GET", headers=None):
        req = Request(base.rstrip("/") + caminho, method=metodo, headers=headers or {})
        try:
            resposta = urlopen(req, timeout=90)
        except HTTPError as erro:
            resposta = erro
        with resposta:
            assert resposta.status == status, (caminho, resposta.status, status)
            return resposta.read(), resposta.headers

    for caminho in ("/", "/docs", "/redoc", "/static/site.js", "/static/style.css"):
        assert consultar(caminho)[0], caminho
    spec = json.loads(consultar("/openapi.json")[0])
    assert spec["info"]["version"] == "3.1.0"
    assert set(spec["paths"]) == ROTAS_PUBLICAS
    for caminho in ROTAS_PUBLICAS:
        assert set(spec["paths"][caminho]) == {"get"}, caminho
    respostas = {caminho: json.loads(consultar(caminho)[0]) for caminho in ROTAS_PUBLICAS}
    pof = respostas["/pof/publico"]
    meta = respostas["/pof/metadados"]
    assert meta["modo"] == "publico" and pof["revisao"] == meta["revisao"]
    assert len(pof["categorias"]) == 6
    for categoria in pof["categorias"]:
        assert set(categoria) == {"categoria", "registros_amostrais_aproximados",
                                  "despesa_media_mensal_por_uc_rs_aproximada"}
        assert categoria["registros_amostrais_aproximados"] % 10 == 0
    assert respostas["/preferencias"]["registros"] == 84
    assert {f["id"] for f in respostas["/fontes"]["bases"]} == {"pof", "freire"}
    variaveis = respostas["/dicionario"]["variaveis"]
    assert len(variaveis) == 188 and all(v["base"] == "freire" for v in variaveis)

    consultar("/pof/publico?uf=26", 422)
    for caminho in ("/pof/aquisicoes", "/pof/analitica/resumo-economico", "/freire/sabores",
                    "/frente-c/visao-geral", "/data/evidencias_cientificas.db",
                    "/static/evidencias_cientificas.db", "/data/backups/biodessert-antes-pof.tar.gz"):
        consultar(caminho, 404)
    consultar("/avaliacoes", 404, metodo="POST")
    _, headers = consultar("/pof/publico", headers={"Origin": "https://origem-nao-autorizada.invalid"})
    assert "Access-Control-Allow-Origin" not in headers
    if origem:
        pedido = {"Origin": origem, "Access-Control-Request-Method": "GET"}
        _, headers = consultar("/pof/publico", metodo="OPTIONS", headers=pedido)
        assert headers["Access-Control-Allow-Origin"] == origem
        assert headers["Access-Control-Allow-Methods"] == "GET"
        assert "Access-Control-Allow-Credentials" not in headers
        pedido["Access-Control-Request-Method"] = "POST"
        consultar("/pof/publico", 400, metodo="OPTIONS", headers=pedido)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", help="Endereço base da API pública")
    parser.add_argument("--origem", help="Origem HTTPS cadastrada para testar CORS")
    args = parser.parse_args()
    verificar(args.base, args.origem)
    print("Integração pública aprovada por HTTP.")
