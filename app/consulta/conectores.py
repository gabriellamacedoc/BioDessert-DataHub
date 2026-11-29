"""Consulta direta à Open Food Facts, sem armazenar respostas."""
from math import isfinite

from app.consulta import transporte

CATEGORIAS = {
    "iogurtes": "en:yogurts",
    "kefir": "en:kefirs",
    "leites-fermentados": "en:fermented-milk-products",
    "sobremesas-lacteas": "en:dairy-desserts",
    "pudins": "en:puddings",
    "mousses": "en:mousses",
}
CAMPOS_OFF = ("code", "product_name", "brands", "categories_tags", "countries_tags", "ingredients_text",
              "ingredients_tags", "labels_tags", "nutriments", "nutrition_data_per", "quantity")
NUTRIENTES = {"energy-kcal": "kcal", "proteins": "g", "sugars": "g", "fat": "g", "fiber": "g", "sodium": "g", "calcium": "g"}


def texto(valor, limite=450):
    return valor.strip()[:limite] or None if isinstance(valor, str) else None


def lista(valores, limite=30):
    return [v for x in valores[:limite] if (v := texto(x, 220))] if isinstance(valores, list) else []


def numero(x):
    return x if type(x) in (float, int) and isfinite(x) else None


def objeto(x):
    return x if isinstance(x, dict) else {}


def inteiro(valor):
    if type(valor) is int and valor >= 0:
        return valor
    return None


def normalizar_produto(row):
    n = objeto(row.get("nutriments"))
    codigo = texto(row.get("code"), 24)
    marcadores = lista(row.get("labels_tags"))
    medidas = {}
    for nome, unidade in NUTRIENTES.items():
        valor = numero(n.get(nome + "_100g"))
        if valor is not None:
            medidas[nome] = {
                "valor": valor,
                "unidade_normalizada_off": unidade,
                "campo_origem": nome + "_100g",
                "unidade_declarada_origem": texto(n.get(nome + "_unit"), 20),
                "base_declarada_origem": texto(row.get("nutrition_data_per"), 30),
            }
    return {
        "codigo_barras": codigo, "nome": texto(row.get("product_name")),
        "marca": texto(row.get("brands")), "categorias": lista(row.get("categories_tags")),
        "paises": lista(row.get("countries_tags")), "ingredientes": texto(row.get("ingredients_text"), 3000),
        "ingredientes_tags": lista(row.get("ingredients_tags"), 100), "alegacoes_rotulo": marcadores,
        "nutrientes": medidas, "quantidade_embalagem": texto(row.get("quantity")),
        "referencia": "https://world.openfoodfacts.org/product/" + codigo if codigo and codigo.isascii() and codigo.isdecimal() else None,
    }


def buscar_produtos(categoria, pais, marca, limite, pagina):
    params = {"categories_tags": CATEGORIAS[categoria], "page_size": limite, "page": pagina, "fields": ",".join(CAMPOS_OFF)}
    if pais:
        params["countries_tags"] = "en:" + pais
    if marca:
        params["brands_tags"] = marca
    dados = transporte.consultar("off_busca", params)
    rows = dados.get("products")
    if not isinstance(rows, list):
        raise transporte.FalhaFonte("A busca OFF não trouxe a lista de produtos esperada.")
    return [normalizar_produto(r) for r in rows[:limite] if isinstance(r, dict)], inteiro(dados.get("count"))


def produto(codigo):
    dados = transporte.consultar("off_produto", {"fields": ",".join(CAMPOS_OFF)}, codigo=codigo)
    if dados.get("status") == 0:
        return [], 0
    p = dados.get("product")
    if not isinstance(p, dict):
        raise transporte.FalhaFonte("A resposta OFF não identificou o produto.")
    return [normalizar_produto({"code": codigo, **p})], 1
