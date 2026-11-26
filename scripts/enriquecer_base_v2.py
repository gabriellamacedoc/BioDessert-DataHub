import pandas as pd
import json
import re
import unicodedata
from pathlib import Path

PASTA = Path("data/processed")

df = pd.read_csv(
    PASTA / "base_validada_v2.csv",
    dtype={"codigo_barras": str}
)

with open(
    "data/raw/base_ampliada_v2.json",
    encoding="utf-8"
) as arquivo:
    base = json.load(arquivo)

produtos = {
    str(p["code"]): p
    for p in base["produtos"]
    if p.get("code")
}

def normalizar(texto):
    texto = str(texto or "").lower()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", texto).strip()

def identificar(texto, termos):
    texto = normalizar(texto)

    encontrados = []

    for nome, variantes in termos.items():
        for variante in variantes:
            padrao = (
                r"\b"
                + re.escape(normalizar(variante))
                + r"\b"
            )

            if re.search(padrao, texto):
                encontrados.append(nome)
                break

    return ", ".join(encontrados) or None

SABORES = {
    "Morango": ["morango", "strawberry", "fresa"],
    "Chocolate": ["chocolate", "chocolat"],
    "Baunilha": ["baunilha", "vanilla", "vainilla"],
    "Coco": ["coco", "coconut"],
    "Natural": ["natural", "plain"],
    "Banana": ["banana"],
    "Manga": ["manga", "mango"],
    "Maracuja": ["maracuja", "passion fruit"],
    "Abacaxi": ["abacaxi", "pineapple"],
    "Pessego": ["pessego", "peach"],
    "Uva": ["uva", "grape"],
    "Ameixa": ["ameixa", "plum"],
    "Caramelo": ["caramelo", "caramel"],
    "Doce de leite": ["doce de leite", "dulce de leche"],
    "Limao": ["limao", "lemon", "lime"],
    "Acai": ["acai"],
    "Mirtilo": ["mirtilo", "blueberry"],
    "Frutas vermelhas": ["frutas vermelhas", "red berries"],
    "Framboesa": ["framboesa", "raspberry"],
    "Mel": ["mel", "honey"],
    "Maca": ["maca", "apple"],
    "Laranja": ["laranja", "orange"],
    "Cereja": ["cereja", "cherry"],
    "Cafe": ["cafe", "coffee"],
    "Pistache": ["pistache", "pistachio"],
    "Aveia": ["aveia", "oats"],
    "Cenoura": ["cenoura", "carrot"],
    "Frutas": ["vitamina de frutas", "salada de frutas"]
}

ACUCARES = {
    "Acucar": ["acucar", "sugar", "sacarose"],
    "Glicose": ["glicose", "glucose"],
    "Frutose": ["frutose", "fructose"],
    "Mel": ["mel", "honey"],
    "Dextrose": ["dextrose"],
    "Xarope de glicose": ["xarope de glicose", "glucose syrup"],
    "Acucar invertido": ["acucar invertido"],
    "Maltodextrina": ["maltodextrina", "maltodextrin"]
}

ADOCANTES = {
    "Sucralose": ["sucralose"],
    "Stevia": ["stevia", "estevia", "glicosideos de esteviol"],
    "Aspartame": ["aspartame"],
    "Acesulfame K": ["acesulfame", "acesulfame k"],
    "Eritritol": ["eritritol", "erythritol"],
    "Xilitol": ["xilitol", "xylitol"],
    "Sorbitol": ["sorbitol"],
    "Maltitol": ["maltitol"],
    "Sacarina": ["sacarina", "saccharin"],
    "Ciclamato": ["ciclamato", "cyclamate"]
}

MICRORGANISMOS = {
    "Lactobacillus": ["lactobacillus"],
    "Bifidobacterium": ["bifidobacterium"],
    "Lacticaseibacillus": ["lacticaseibacillus"],
    "Lactiplantibacillus": ["lactiplantibacillus"],
    "Streptococcus thermophilus": [
        "streptococcus thermophilus"
    ],
    "Saccharomyces": ["saccharomyces"],
    "Lactococcus": ["lactococcus"]
}

PREBIOTICOS = {
    "Inulina": ["inulina", "inulin"],
    "FOS": ["fos", "frutooligossacarideos"],
    "GOS": ["gos", "galactooligossacarideos"],
    "Polidextrose": ["polidextrose", "polydextrose"]
}

TEXTURAS = {
    "Cremoso": ["cremoso", "creamy", "cremosa"],
    "Liquido": ["liquido", "drinking"],
    "Consistente": ["consistente", "thick"],
    "Aerado": ["aerado", "mousse"],
    "Com pedacos": ["com pedacos", "fruit pieces"]
}

novos_registros = []

for _, linha in df.iterrows():

    codigo = linha["codigo_barras"]
    produto = produtos.get(codigo, {})

    nome = (
        produto.get("product_name_pt")
        or produto.get("product_name")
        or ""
    )

    marca = produto.get("brands") or ""

    ingredientes = (
        produto.get("ingredients_text_pt")
        or produto.get("ingredients_text")
        or ""
    )

    selos = " ".join([
        produto.get("labels") or "",
        " ".join(produto.get("labels_tags") or [])
    ]).replace("-", " ")

    rotulo = nome + " " + selos
    texto = rotulo + " " + ingredientes

    nutrientes = produto.get("nutriments") or {}

    tags = produto.get("categories_tags") or []

    if "en:kefir" in tags:
        categoria = "Kefir"
    elif "en:greek-yogurts" in tags:
        categoria = "Iogurte grego"
    elif "en:yogurts" in tags:
        categoria = "Iogurte"
    elif "en:fermented-milks" in tags:
        categoria = "Leite fermentado"
    elif "en:milk-puddings" in tags:
        categoria = "Pudim lacteo"
    elif "en:dairy-desserts" in tags:
        categoria = "Sobremesa lactea"
    else:
        categoria = "Outros - revisar"

    alegacao_probiotica = identificar(
        rotulo,
        {
            "Mencao identificada": [
                "probiotico", "probioticos",
                "probiotic", "probiotics"
            ]
        }
    )

    sem_gluten = identificar(
        rotulo,
        {
            "Mencao identificada": [
                "sem gluten", "gluten free",
                "nao contem gluten", "no gluten"
            ]
        }
    )

    novos_registros.append({
        "codigo_barras": codigo,
        "marca_padronizada": normalizar(marca) or None,
        "categoria_padronizada": categoria,
        "sabores_padronizados": identificar(
            nome + " " + str(produto.get("flavors") or ""),
            SABORES
        ),
        "ingredientes_associados_a_sabores": identificar(
            ingredientes, SABORES
        ),
        "textura_mencionada": identificar(nome, TEXTURAS),
        "ingredientes_acucarados_e_derivados": identificar(
            ingredientes, ACUCARES
        ),
        "tipos_adocantes": identificar(
            ingredientes, ADOCANTES
        ),
        "microrganismos_identificados": identificar(
            texto, MICRORGANISMOS
        ),
        "alegacao_probiotica": (
            alegacao_probiotica
            or ("Nao identificada" if rotulo.strip() else None)
        ),
        "ingredientes_potencial_prebiotico": identificar(
            ingredientes, PREBIOTICOS
        ),
        "sem_gluten": (
            sem_gluten
            or ("Nao identificada" if rotulo.strip() else None)
        ),
        "acucares_adicionados_100g": nutrientes.get(
            "added-sugars_100g"
        ),
        "alergenicos_tags": ", ".join(
            produto.get("allergens_tags") or []
        ) or None,
        "categorias_tags": ", ".join(tags) or None,
        "metodo_enriquecimento": "Regras textuais V2",
        "tipo_fonte": "Dados de produtos e rotulos"
    })

novos = pd.DataFrame(novos_registros)

df = df.merge(
    novos,
    on="codigo_barras",
    how="left",
    validate="one_to_one"
)

campo = "acucares_adicionados_100g"

df[campo] = pd.to_numeric(
    df[campo], errors="coerce"
)

suspeitos = (
    (df[campo] < 0)
    | (df[campo] > 100)
    | (df[campo] > df["acucares_100g"] + 0.5)
)

df[campo + "_original"] = df[campo]
df.loc[suspeitos, campo] = None

df["alerta_acucares_adicionados"] = suspeitos

df.to_csv(
    PASTA / "base_enriquecida_v2.csv",
    index=False,
    encoding="utf-8-sig"
)

df.to_json(
    PASTA / "base_enriquecida_v2.json",
    orient="records",
    indent=4,
    force_ascii=False
)

df.to_excel(
    PASTA / "base_enriquecida_v2.xlsx",
    index=False
)

print("\n=== BIODESSERT DATAHUB ===")
print("BASE ENRIQUECIDA V2")
print("Total de produtos:", len(df))
print("Total de campos:", len(df.columns))
print("Marcas padronizadas:",
      df["marca_padronizada"].nunique())

print("\nCATEGORIAS:")
print(df["categoria_padronizada"].value_counts())

print("\nSABORES IDENTIFICADOS:")
print(df["sabores_padronizados"]
      .dropna().str.split(", ").explode()
      .value_counts().head(15))

print("\nINFORMACOES ENRIQUECIDAS:")

campos = [
    "sabores_padronizados",
    "textura_mencionada",
    "ingredientes_acucarados_e_derivados",
    "tipos_adocantes",
    "microrganismos_identificados",
    "ingredientes_potencial_prebiotico",
    "acucares_adicionados_100g",
    "alergenicos_tags"
]

for campo in campos:
    print(campo, ":", df[campo].notna().sum())

print("\nALEGACOES PROBIOTICAS:")
print(df["alegacao_probiotica"].value_counts())

print("\nALERTAS DE ACUCARES ADICIONADOS:")
print(df["alerta_acucares_adicionados"].sum())

print("\nEnriquecimento concluido!")
