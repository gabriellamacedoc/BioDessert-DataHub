import argparse
import json
import re
import time
from contextlib import closing
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

from app.database import RAIZ
from app.services.filtros import normalizar_texto
from scripts.snapshots import calcular_sha256, criar_pasta_snapshot, finalizar_snapshot, salvar_json

URL = "https://world.openfoodfacts.org/api/v2/search"
CATEGORIAS = (
    "probiotic-yogurts", "greek-yogurts", "milk-puddings", "dessert-creams",
    "fermented-milks", "kefir", "dairy-desserts", "yogurts", "fermented-milk-products",
)
ROTULOS = ("no-added-sugar", "lactose-free", "high-proteins", "high-fibre")
CAMPOS = (
    "code,product_name,product_name_pt,product_name_en,product_name_es,generic_name,brands,"
    "categories,categories_tags,ingredients_text,ingredients_text_pt,ingredients,"
    "ingredients_tags,ingredients_analysis_tags,allergens,allergens_tags,traces,"
    "nutriments,labels,labels_tags,quantity,serving_size,packaging,packaging_tags,"
    "countries,countries_tags,stores,purchase_places,origins,additives_tags,nutriscore_grade,"
    "nova_group,flavors,lang,image_front_url,image_nutrition_url,image_ingredients_url,last_modified_t"
)
TERMOS = {
    "funcional": "funcional|functional",
    "probiotico": "probiot|culturas vivas|live cultures",
    "prebiotico": "prebiot|inulin|polidextros|polydextros",
    "simbiotico": "simbiot|synbiot",
    "proteico": "proteic|high protein|alto teor proteico|alto en proteina",
    "grego": "grego|grega|greek|griego",
    "sem_adicao_acucar": "sem adicao de acucar|no added sugars?|sin azucar(?:es)? anadid",
    "sobremesa_lactea": "sobremesa lactea|dairy dessert|postre lacteo",
    "mousse": "mousse|muse",
    "pudim": "pudim|pudding|flan",
    "kefir": "kefir",
    "leite_fermentado": "leite fermentado|fermented milk|leche fermentada",
    "fibras": "fibra|fibre|fiber",
    "vitaminas_minerais": "vitamin|minera|fortific|enriquec",
    "sem_lactose": "sem lactose|lactose[- ]free|sin lactosa",
    "morango": "morango|strawberr|fresa|frutilla",
    "frutas_vermelhas": "frutas vermelhas|red berries|frutos rojos|frutas rojas",
    "baunilha": "baunilha|vanilla|vainilla",
    "natural": r"\bnatural\b|\bplain\b",
    "maracuja": "maracuja|maracuya|passion fruit",
    "coco": r"\bcoco\b|coconut",
    "abacaxi": "abacaxi|pineapple|pina|anana",
    "pistache": "pistach",
    "amora": r"\bamora\b|blackberr|\bmora\b",
    "mel": r"\bmel\b|\bhoney\b|\bmiel\b",
}


def prioridades(produto):
    texto = normalizar_texto(" ".join(
        str(produto.get(campo) or "") for campo in (
            "product_name", "product_name_pt", "product_name_en", "product_name_es",
            "generic_name", "flavors", "ingredients_text", "ingredients_text_pt", "labels", "labels_tags",
        )
    ))
    return [tema for tema, expressao in TERMOS.items() if re.search(expressao, texto.replace("-", " "))]


def plano():
    raras, gerais = CATEGORIAS[:6], CATEGORIAS[6:]
    return [
        *({"categories_tags": f"en:{categoria}", "page": 1} for categoria in raras),
        *({"categories_tags": "en:yogurts", "labels_tags": f"en:{rotulo}", "page": 1} for rotulo in ROTULOS),
        *({"categories_tags": f"en:{categoria}", "page": pagina}
          for pagina in (1, 2, 3, 4, 5) for categoria in gerais),
    ]


def espera_servidor(valor):
    if not valor:
        return 30
    try:
        return max(0, int(valor))
    except ValueError:
        try:
            return max(0, (parsedate_to_datetime(valor) - datetime.now(timezone.utc)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            return 30


def consultar(sessao, consulta, antes_requisicao, registrar):
    for tentativa in (1, 2):
        antes_requisicao()
        try:
            resposta = sessao.get(URL, params=consulta, timeout=25)
            if resposta.status_code in (429, 503):
                registrar(tentativa, "limite_ou_indisponibilidade", resposta.status_code)
                return None, espera_servidor(resposta.headers.get("Retry-After"))
            resposta.raise_for_status()
            dados = resposta.json()
            itens = dados["products"]
            if not isinstance(itens, list) or any(not isinstance(item, dict) for item in itens):
                raise ValueError("Formato inesperado de produtos")
        except (requests.RequestException, ValueError, KeyError) as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            registrar(tentativa, type(exc).__name__, status)
            if status is not None and status < 500:
                break
        else:
            registrar(tentativa, "sucesso" if itens else "sem_resultados", resposta.status_code)
            return itens, None
    return None, None


def coletar(sessao, estado, arquivo, *, limite, tamanho, meta):
    produtos = {p["code"]: p for p in estado["produtos"]}
    anteriores = set(estado["codigos_referencia"])
    concluidas = {c["indice"] for c in estado["consultas"] if c["situacao"] in ("sucesso", "sem_resultados")}
    esgotadas = {c["filtro"] for c in estado["consultas"] if c["situacao"] == "sem_resultados"}
    proxima = estado.get("retomar_apos_epoch", 0)
    usadas = 0

    def regular():
        nonlocal proxima, usadas
        time.sleep(max(0, proxima - time.time()))
        proxima = time.time() + 7
        usadas += 1
        estado["retomar_apos_epoch"] = proxima

    for indice, filtros in enumerate(plano()):
        filtro = json.dumps({k: v for k, v in filtros.items() if k != "page"}, sort_keys=True)
        if indice in concluidas or filtro in esgotadas:
            continue
        if usadas + 2 > limite or len(produtos.keys() - anteriores) >= meta:
            break
        consulta = {**filtros, "countries_tags": "en:brazil", "page_size": tamanho, "fields": CAMPOS}

        def registrar(tentativa, situacao, http):
            linha = {"indice": indice, "filtro": filtro, "parametros": consulta, "tentativa": tentativa,
                     "situacao": situacao, "http": http, "utc": datetime.now(timezone.utc).isoformat()}
            estado["consultas"].append(linha)
            if situacao not in ("sucesso", "sem_resultados"):
                estado["falhas"].append(linha)
                salvar_json(arquivo, estado)

        itens, pausa = consultar(sessao, consulta, regular, registrar)
        if itens is not None:
            novos = 0
            descartados = 0
            for produto in itens:
                codigo = str(produto.get("code") or "").strip()
                if not codigo.isascii() or not codigo.isdecimal() or not 8 <= len(codigo) <= 14:
                    descartados += 1
                    continue
                if "en:brazil" not in (produto.get("countries_tags") or []):
                    descartados += 1
                    continue
                if codigo not in produtos:
                    novos += 1
                    nome = produto.get("product_name_pt") or produto.get("product_name")
                    produtos[codigo] = {
                        **produto, "code": codigo, "product_name": nome,
                        "categorias_coleta": [filtros["categories_tags"]],
                        "prioridades_v3": prioridades(produto),
                        "data_extracao_v3": datetime.now(timezone.utc).isoformat(),
                    }
            estado["consultas"][-1].update(retornados=len(itens), novos_unicos=novos,
                                            duplicados=len(itens) - novos - descartados, descartados=descartados)
            if not itens:
                esgotadas.add(filtro)
        estado["produtos"] = list(produtos.values())
        if pausa is not None:
            estado["retomar_apos_epoch"] = max(proxima, time.time() + pausa)
        salvar_json(arquivo, estado)
        if pausa is not None or (itens is None and estado["consultas"][-1]["http"] is None):
            break
    return estado


def main():
    parser = argparse.ArgumentParser(description="Coleta direcionada e retomável para a v3.0 candidata.")
    parser.add_argument("--anterior", type=Path, default=RAIZ / "data/raw/base_ampliada_v2.json")
    parser.add_argument("--retomar", type=Path, help="progresso.json anterior. A saída será um novo snapshot.")
    parser.add_argument("--limite-requisicoes", type=int, default=16)
    parser.add_argument("--tamanho-pagina", type=int, default=20)
    parser.add_argument("--meta-novos-brutos", type=int, default=230)
    args = parser.parse_args()
    if not 2 <= args.limite_requisicoes <= 30 or not 1 <= args.tamanho_pagina <= 30:
        parser.error("Use 2–30 requisições e 1–30 resultados por página.")
    if args.meta_novos_brutos < 1:
        parser.error("A meta deve ser positiva.")
    origem = args.retomar or args.anterior
    origem_sha = calcular_sha256(origem)
    anterior = json.loads(origem.read_text())
    if args.retomar and anterior.get("tamanho_pagina") != args.tamanho_pagina:
        parser.error("Na retomada, use o tamanho de página original.")
    pasta = criar_pasta_snapshot(RAIZ / "data/raw/snapshots", "v3.0")
    estado = anterior if args.retomar else {
        "produtos": anterior["produtos"],
        "codigos_referencia": [p["code"] for p in anterior["produtos"]],
        "consultas": [], "falhas": [], "tamanho_pagina": args.tamanho_pagina,
    }
    estado["data_extracao"] = datetime.now(timezone.utc).isoformat()
    estado["versao"] = "3.0 candidata"
    progresso = pasta / "progresso.json"
    salvar_json(progresso, estado)
    print(f"Progresso: {progresso}", flush=True)
    with closing(requests.Session()) as sessao:
        sessao.headers["User-Agent"] = "BioDessertDataHub/3.0 (academic research, FACEPE Frente C)"
        coletar(sessao, estado, progresso, limite=args.limite_requisicoes,
                tamanho=args.tamanho_pagina, meta=args.meta_novos_brutos)
    print(finalizar_snapshot(
        pasta, estado, versao="v3.0", fonte=URL, anterior=origem, sha256_anterior=origem_sha,
    ))


if __name__ == "__main__":
    main()
