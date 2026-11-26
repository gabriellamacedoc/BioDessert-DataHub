
import pandas as pd
import json

dados = pd.read_csv(
    "data/processed/base_ampliada.csv",
    dtype={"codigo_barras": str}
)

with open(
    "data/raw/base_ampliada.json",
    encoding="utf-8"
) as arquivo:
    coleta = json.load(arquivo)


print("\n===== RESUMO DA BASE =====")

print("Total de produtos:", len(dados))
print("Total de campos:", len(dados.columns))
print("Marcas distintas:", dados["marca"].nunique())
print("Produtos duplicados:",
      dados["codigo_barras"].duplicated().sum())

print("Completude média:",
      round(dados["completude"].mean(), 2), "%")


print("\n===== RESULTADOS POR CONSULTA =====")

for consulta in coleta["consultas"]:
    print(
        consulta["categoria"],
        len(consulta["dados"].get("products", []))
    )

print("\n===== CONSULTAS COM FALHA =====")

for falha in coleta["falhas"]:
    print(falha)


print("\n===== QUALIDADE DOS REGISTROS =====")

print(dados["qualidade_registro"].value_counts())


print("\n===== INFORMAÇÕES PARA A FRENTE C =====")

campos = [
    "sabores_identificados",
    "ingredientes",
    "probioticos_mencionados",
    "prebioticos_mencionados",
    "culturas_bacterianas",
    "fibras_mencionadas",
    "adocantes_mencionados",
    "fontes_proteicas",
    "alergenicos",
    "tracos_alergenicos",
    "embalagem",
    "tamanho_porcao",
    "lojas",
    "locais_venda"
]

for campo in campos:

    preenchidos = dados[campo].notna().sum()

    percentual = (
        preenchidos / len(dados) * 100
        if len(dados) else 0
    )

    print(
        f"{campo}: {preenchidos} produtos "
        f"({percentual:.1f}%)"
    )


print("\n===== ALEGAÇÕES DOS PRODUTOS =====")

alegacoes = [
    "sem_lactose",
    "sem_adicao_acucar",
    "zero_acucar",
    "alto_teor_proteico",
    "organico"
]

for campo in alegacoes:

    total = (
        dados[campo] == "Menção identificada"
    ).sum()

    print(f"{campo}: {total} produtos")


print("\n===== SABORES IDENTIFICADOS =====")

print(
    dados["sabores_identificados"]
    .dropna()
    .str.split(", ")
    .explode()
    .value_counts()
)


print("\n===== COMPOSIÇÃO NUTRICIONAL =====")

nutrientes = [
    "acucares_100g",
    "proteinas_100g",
    "fibras_100g",
    "gorduras_100g",
    "calcio_100g",
    "sodio_100g"
]

print(dados[nutrientes].describe().round(3))


print("\n===== CAMPOS MAIS COMPLETOS =====")

print(
    (dados.notna().mean() * 100)
    .sort_values(ascending=False)
    .round(2)
    .to_string()
)

print("\nAvaliação concluída!")
