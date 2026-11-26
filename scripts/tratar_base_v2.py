import argparse
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


# ==========================================
# 1. CONFIGURAÇÕES
# ==========================================

parser = argparse.ArgumentParser(description="Trata a coleta bruta v2.")
parser.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1])
RAIZ = parser.parse_args().raiz

PASTA_RAW = RAIZ / "data" / "raw"
PASTA_PROCESSADOS = RAIZ / "data" / "processed"

PASTA_RAW.mkdir(parents=True, exist_ok=True)
PASTA_PROCESSADOS.mkdir(parents=True, exist_ok=True)

DATA_EXTRACAO = datetime.now(timezone.utc).isoformat()


# ==========================================
# 2. FUNÇÕES AUXILIARES
# ==========================================

def normalizar(texto):

    texto = str(texto or "").lower()

    return "".join(
        letra for letra in unicodedata.normalize(
            "NFD", texto
        )
        if unicodedata.category(letra) != "Mn"
    )


def juntar_lista(lista):

    if not lista:
        return None

    return ", ".join(str(item) for item in lista)


def identificar_termos(texto, termos):

    texto = normalizar(texto)

    encontrados = []

    for termo in termos:

        padrao = (
            r"\b"
            + re.escape(normalizar(termo))
            + r"\b"
        )

        if re.search(padrao, texto):
            encontrados.append(termo)

    return juntar_lista(encontrados)


def identificar_alegacao(texto, termos):

    if not texto:
        return None

    if identificar_termos(texto, termos):
        return "Menção identificada"

    return "Não identificada"


# ==========================================
# 3. TERMOS DE INTERESSE DA FRENTE C
# ==========================================

SABORES = [
    "morango", "chocolate", "baunilha",
    "coco", "frutas vermelhas", "banana",
    "manga", "maracujá", "abacaxi",
    "pêssego", "uva", "ameixa",
    "caramelo", "doce de leite",
    "limão", "natural", "açaí",
    "strawberry", "vanilla", "coconut",
    "blueberry", "peach"
]

PROBIOTICOS = [
    "probiótico", "probióticos",
    "probiotic", "probiotics",
    "Lactobacillus", "Bifidobacterium",
    "Lacticaseibacillus",
    "Lactiplantibacillus",
    "Lactobacillus acidophilus",
    "Bifidobacterium animalis",
    "Lacticaseibacillus casei",
    "Lacticaseibacillus rhamnosus"
]

CULTURAS = [
    "fermento lácteo",
    "fermentos lácteos",
    "culturas lácteas",
    "culturas bacterianas",
    "culturas vivas",
    "Streptococcus thermophilus",
    "Lactobacillus bulgaricus",
    "Lactobacillus",
    "Bifidobacterium"
]

PREBIOTICOS = [
    "inulina", "inulin",
    "frutooligossacarídeos",
    "galactooligossacarídeos",
    "FOS", "GOS",
    "prebiótico", "prebióticos",
    "prebiotic", "prebiotics"
]

FIBRAS = [
    "pectina", "polidextrose",
    "inulina", "fibra alimentar",
    "fibras alimentares",
    "fibra de aveia",
    "fibra de trigo",
    "fibra de chicória",
    "goma acácia"
]

ADOCANTES = [
    "stevia", "estévia",
    "sucralose", "eritritol",
    "xilitol", "aspartame",
    "acesulfame", "acesulfame k",
    "sacarina", "ciclamato",
    "sorbitol", "maltitol",
    "glicosídeos de esteviol"
]

FONTES_PROTEICAS = [
    "whey protein",
    "proteína do soro do leite",
    "proteínas do leite",
    "proteína do leite",
    "caseína", "caseinato",
    "leite em pó"
]


# ==========================================
# 4. CARREGAR SNAPSHOT OPEN FOOD FACTS
# ==========================================


with open(
    PASTA_RAW / "base_ampliada_v2.json",
    encoding="utf-8"
) as arquivo:
    base = json.load(arquivo)

produtos = {
    str(p["code"]): p
    for p in base["produtos"]
    if p.get("code")
}

falhas = base.get("falhas", [])

DATA_EXTRACAO = base.get(
    "data_extracao", DATA_EXTRACAO
)

print("Produtos carregados:", len(produtos))

registros = []

for codigo, produto in produtos.items():

    nutrientes = produto.get("nutriments") or {}

    nome = produto.get("product_name")

    ingredientes = (
        produto.get("ingredients_text_pt")
        or produto.get("ingredients_text")
    )

    selos = produto.get("labels")

    selos_tags = juntar_lista(
        produto.get("labels_tags")
    )

    texto_rotulo = " ".join(
        str(valor)
        for valor in [nome, selos, selos_tags]
        if valor
    ).replace("-", " ")

    texto_ingredientes = ingredientes or ""

    texto_funcional = " ".join([
        texto_rotulo,
        texto_ingredientes
    ])

    sabores_declarados = produto.get("flavors")

    sabores_identificados = identificar_termos(
        " ".join([
            nome or "",
            sabores_declarados or ""
        ]),
        SABORES
    )

    ultima_atualizacao = None

    if produto.get("last_modified_t"):

        try:

            ultima_atualizacao = datetime.fromtimestamp(
                produto["last_modified_t"],
                tz=timezone.utc
            ).isoformat()

        except (ValueError, TypeError, OSError):
            pass

    registro = {

        # IDENTIFICAÇÃO

        "codigo_barras": codigo,
        "nome": nome,
        "nome_generico": produto.get("generic_name"),
        "marca": produto.get("brands"),
        "categoria": produto.get("categories"),

        "categorias_coleta": juntar_lista(
            produto.get("categorias_coleta")
        ),

        # CARACTERÍSTICAS SENSORIAIS

        "sabores_declarados": sabores_declarados,

        "sabores_identificados": sabores_identificados,

        # APRESENTAÇÃO COMERCIAL

        "quantidade": produto.get("quantity"),

        "tamanho_porcao": produto.get("serving_size"),

        "embalagem": produto.get("packaging"),

        "tipos_embalagem": juntar_lista(
            produto.get("packaging_tags")
        ),

        # INGREDIENTES

        "ingredientes": ingredientes,

        "ingredientes_estruturados": (
            json.dumps(
                produto["ingredients"],
                ensure_ascii=False
            )
            if produto.get("ingredients")
            else None
        ),

        "ingredientes_tags": juntar_lista(
            produto.get("ingredients_tags")
        ),

        "aditivos": juntar_lista(
            produto.get("additives_tags")
        ),

        "origem_ingredientes": produto.get("origins"),

        # CARACTERÍSTICAS FUNCIONAIS

        "probioticos_mencionados": identificar_termos(
            texto_funcional,
            PROBIOTICOS
        ),

        "culturas_bacterianas": identificar_termos(
            texto_funcional,
            CULTURAS
        ),

        "prebioticos_mencionados": identificar_termos(
            texto_funcional,
            PREBIOTICOS
        ),

        "fibras_mencionadas": identificar_termos(
            texto_ingredientes,
            FIBRAS
        ),

        "adocantes_mencionados": identificar_termos(
            texto_ingredientes,
            ADOCANTES
        ),

        "fontes_proteicas": identificar_termos(
            texto_ingredientes,
            FONTES_PROTEICAS
        ),

        # RESTRIÇÕES ALIMENTARES

        "alergenicos": produto.get("allergens"),

        "tracos_alergenicos": produto.get("traces"),

        "sem_lactose": identificar_alegacao(
            texto_rotulo,
            [
                "sem lactose",
                "zero lactose",
                "lactose free",
                "0 lactose"
            ]
        ),

        "sem_adicao_acucar": identificar_alegacao(
            texto_rotulo,
            [
                "sem adição de açúcar",
                "sem açúcares adicionados",
                "no added sugar"
            ]
        ),

        "zero_acucar": identificar_alegacao(
            texto_rotulo,
            [
                "zero açúcar",
                "sem açúcar",
                "sugar free"
            ]
        ),

        "alto_teor_proteico": identificar_alegacao(
            texto_rotulo,
            [
                "alto teor de proteínas",
                "rico em proteínas",
                "high protein"
            ]
        ),

        "organico": identificar_alegacao(
            texto_rotulo,
            [
                "orgânico",
                "organic"
            ]
        ),

        "classificacao_ingredientes": juntar_lista(
            produto.get("ingredients_analysis_tags")
        ),

        # COMPOSIÇÃO NUTRICIONAL

        "energia_kcal_100g": nutrientes.get(
            "energy-kcal_100g"
        ),

        "proteinas_100g": nutrientes.get(
            "proteins_100g"
        ),

        "acucares_100g": nutrientes.get(
            "sugars_100g"
        ),

        "carboidratos_100g": nutrientes.get(
            "carbohydrates_100g"
        ),

        "gorduras_100g": nutrientes.get(
            "fat_100g"
        ),

        "gorduras_saturadas_100g": nutrientes.get(
            "saturated-fat_100g"
        ),

        "fibras_100g": nutrientes.get(
            "fiber_100g"
        ),

        "calcio_100g": nutrientes.get(
            "calcium_100g"
        ),

        "sodio_100g": nutrientes.get(
            "sodium_100g"
        ),

        "sal_100g": nutrientes.get(
            "salt_100g"
        ),

        "ferro_100g": nutrientes.get(
            "iron_100g"
        ),

        "potassio_100g": nutrientes.get(
            "potassium_100g"
        ),

        "magnesio_100g": nutrientes.get(
            "magnesium_100g"
        ),

        "vitamina_d_100g": nutrientes.get(
            "vitamin-d_100g"
        ),

        "vitamina_b12_100g": nutrientes.get(
            "vitamin-b12_100g"
        ),

        # ROTULAGEM

        "selos": selos,
        "selos_tags": selos_tags,

        "nutriscore": produto.get("nutriscore_grade"),

        "nova_group": produto.get("nova_group"),

        # COMERCIALIZAÇÃO

        "paises": produto.get("countries"),

        "lojas": produto.get("stores"),

        "locais_venda": produto.get("purchase_places"),

        # IMAGENS

        "imagem_produto": produto.get("image_front_url"),

        "imagem_rotulo_nutricional": produto.get(
            "image_nutrition_url"
        ),

        "imagem_ingredientes": produto.get(
            "image_ingredients_url"
        ),

        # RASTREABILIDADE

        "idioma": produto.get("lang"),

        "ultima_atualizacao": ultima_atualizacao,

        "data_extracao": DATA_EXTRACAO,

        "url_produto": (
            f"https://world.openfoodfacts.org/product/{codigo}"
        ),

        "fonte": "Open Food Facts",

        "licenca_base": "ODbL"

    }

    registros.append(registro)


# ==========================================
# 7. LIMPEZA E QUALIDADE DOS DADOS
# ==========================================

tabela = pd.DataFrame(registros)

tabela = tabela.replace(
    r"^\s*$",
    None,
    regex=True
)

tabela = tabela.drop_duplicates(
    subset=["codigo_barras"]
)

campos_nutricionais = [
    coluna for coluna in tabela.columns
    if coluna.endswith("_100g")
]

for coluna in campos_nutricionais:

    tabela[coluna] = pd.to_numeric(
        tabela[coluna],
        errors="coerce"
    )

    tabela.loc[
        tabela[coluna] < 0,
        coluna
    ] = None


campos_essenciais = [
    "nome",
    "marca",
    "categoria",
    "ingredientes",
    "quantidade",
    "energia_kcal_100g",
    "proteinas_100g",
    "acucares_100g",
    "gorduras_100g"
]

tabela["completude"] = (
    tabela[campos_essenciais]
    .notna()
    .mean(axis=1) * 100
).round(2)


def classificar_completude(valor):

    if valor >= 80:
        return "Alta"

    if valor >= 50:
        return "Média"

    return "Baixa"


tabela["qualidade_registro"] = tabela[
    "completude"
].apply(classificar_completude)

tabela = tabela.sort_values(
    by="completude",
    ascending=False
)


# ==========================================
# 8. RELATÓRIO DE QUALIDADE
# ==========================================

relatorio = pd.DataFrame({

    "campo": tabela.columns,

    "preenchidos": tabela.notna().sum().values,

    "ausentes": tabela.isna().sum().values,

    "percentual_preenchimento": (
        tabela.notna().mean() * 100
    ).round(2).values

})


# ==========================================
# 9. EXPORTAR OS RESULTADOS
# ==========================================

tabela.to_csv(
    PASTA_PROCESSADOS / "base_tratada_v2.csv",
    index=False,
    encoding="utf-8-sig"
)

tabela.to_json(
    PASTA_PROCESSADOS / "base_tratada_v2.json",
    orient="records",
    indent=4,
    force_ascii=False
)

with pd.ExcelWriter(
    PASTA_PROCESSADOS / "base_tratada_v2.xlsx",
    engine="openpyxl"
) as arquivo:

    tabela.to_excel(
        arquivo,
        sheet_name="Produtos",
        index=False
    )

    relatorio.to_excel(
        arquivo,
        sheet_name="Qualidade dos dados",
        index=False
    )

relatorio.to_csv(
    PASTA_PROCESSADOS / "qualidade_v2.csv",
    index=False,
    encoding="utf-8-sig"
)


# ==========================================
# 10. APRESENTAR RESULTADOS
# ==========================================

print("\n====================================")
print("BIODESSERT DATAHUB - FRENTE C")
print("====================================")

print("\nTotal de produtos:", len(tabela))
print("Total de campos:", len(tabela.columns))
print("Consultas com falha:", len(falhas))

print("\nQUALIDADE DOS REGISTROS:")

print(
    tabela["qualidade_registro"].value_counts()
)

print("\nCOMPLETUDE MÉDIA:")

print(
    round(tabela["completude"].mean(), 2),
    "%"
)

print("\nPRODUTOS COM INGREDIENTES:")

print(tabela["ingredientes"].notna().sum())

print("\nMENÇÕES A PROBIÓTICOS:")

print(
    tabela["probioticos_mencionados"]
    .notna()
    .sum()
)

print("\nMENÇÕES A PREBIÓTICOS:")

print(
    tabela["prebioticos_mencionados"]
    .notna()
    .sum()
)

print("\nPRODUTOS COM ADOÇANTES IDENTIFICADOS:")

print(
    tabela["adocantes_mencionados"]
    .notna()
    .sum()
)

print("\nAMOSTRA DOS PRODUTOS:")

print(tabela[[
    "nome",
    "marca",
    "sabores_identificados",
    "proteinas_100g",
    "acucares_100g",
    "completude"
]].head(10).to_string(index=False))

print("\nCAMPOS DISPONÍVEIS:")

for coluna in tabela.columns:
    print("-", coluna)

print("\nExtração concluída com sucesso!")
print("Arquivos salvos em:", PASTA_PROCESSADOS)
