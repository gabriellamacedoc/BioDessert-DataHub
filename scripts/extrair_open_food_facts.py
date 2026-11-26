
import requests
import pandas as pd
import json
from pathlib import Path

url = "https://world.openfoodfacts.org/api/v2/search"

headers = {
    "User-Agent": "BioDessertDataHub/0.1 (academic research)"
}

parametros = {
    "categories_tags": "en:yogurts",
    "countries_tags": "en:brazil",
    "page_size": 20,
    "page": 1,
    "fields": (
        "code,product_name,brands,categories,"
        "ingredients_text,ingredients,allergens,"
        "nutriments,labels,quantity,countries"
    )
}

ARQUIVO_BRUTO = Path("data/raw/produtos_lacteos.json")
if ARQUIVO_BRUTO.exists():
    raise SystemExit("O snapshot histórico já existe. Use python -m scripts.ampliar_coleta.")

try:
    resposta = requests.get(
        url,
        params=parametros,
        headers=headers,
        timeout=60
    )

    resposta.raise_for_status()
    dados = resposta.json()

    produtos = dados.get("products", [])

    print("Consulta realizada com sucesso!")
    print("Produtos recuperados:", len(produtos))

    if not produtos:
        print("Nenhum produto encontrado.")
        raise SystemExit

    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("data/processed").mkdir(parents=True, exist_ok=True)

    # Salvar os dados originais em JSON
    with open(
        ARQUIVO_BRUTO,
        "x",
        encoding="utf-8"
    ) as arquivo:
        json.dump(
            dados,
            arquivo,
            indent=4,
            ensure_ascii=False
        )

    registros = []

    for produto in produtos:

        nutrientes = produto.get("nutriments") or {}

        registros.append({
            "codigo_barras": produto.get("code"),
            "nome": produto.get("product_name"),
            "marca": produto.get("brands"),
            "categoria": produto.get("categories"),
            "ingredientes": produto.get("ingredients_text"),
            "alergenicos": produto.get("allergens"),
            "quantidade": produto.get("quantity"),
            "energia_kcal_100g": nutrientes.get(
                "energy-kcal_100g"
            ),
            "proteinas_100g": nutrientes.get(
                "proteins_100g"
            ),
            "acucares_100g": nutrientes.get(
                "sugars_100g"
            ),
            "gorduras_100g": nutrientes.get(
                "fat_100g"
            ),
            "carboidratos_100g": nutrientes.get(
                "carbohydrates_100g"
            ),
            "sodio_100g": nutrientes.get(
                "sodium_100g"
            ),
            "selos": produto.get("labels"),
            "paises": produto.get("countries"),
            "fonte": "Open Food Facts"
        })

    tabela = pd.DataFrame(registros)

    print("\nAMOSTRA DOS PRODUTOS:")
    print(tabela[[
        "nome",
        "marca",
        "proteinas_100g",
        "acucares_100g"
    ]].to_string(index=False))

    print("\nCAMPOS DISPONÍVEIS:")
    print(tabela.columns.tolist())

    tabela.to_csv(
        "data/processed/produtos_lacteos.csv",
        index=False,
        encoding="utf-8-sig"
    )

    tabela.to_excel(
        "data/processed/produtos_lacteos.xlsx",
        index=False
    )

    print("\nArquivos salvos com sucesso!")

except requests.exceptions.RequestException as erro:
    print("Erro ao consultar a API:", erro)
