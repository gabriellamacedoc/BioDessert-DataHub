
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Carregar os dados extraídos
dados = pd.read_csv(
    "data/processed/produtos_lacteos.csv",
    dtype={"codigo_barras": str}
)

Path("graficos").mkdir(exist_ok=True)

# Informações gerais
print("\n===== INFORMAÇÕES GERAIS =====")
print("Total de produtos:", len(dados))
print("Total de campos:", len(dados.columns))
print("Total de marcas:", dados["marca"].nunique())

# Identificar os campos disponíveis
print("\n===== CAMPOS DISPONÍVEIS =====")

for coluna in dados.columns:
    print(coluna)

# Identificar dados ausentes
print("\n===== DADOS AUSENTES =====")
print(dados.isnull().sum())

# Informações nutricionais
colunas = [
    "energia_kcal_100g",
    "proteinas_100g",
    "acucares_100g",
    "gorduras_100g",
    "carboidratos_100g",
    "sodio_100g"
]

print("\n===== ESTATÍSTICAS NUTRICIONAIS =====")
print(dados[colunas].describe().round(2))

# Visualizar ingredientes
print("\n===== INGREDIENTES DOS PRODUTOS =====")

for _, produto in dados.iterrows():
    print("\nProduto:", produto["nome"])
    print("Ingredientes:", produto["ingredientes"])

# Gráfico 1 - Produtos por marca
plt.figure(figsize=(12, 6))

dados["marca"].value_counts().plot(
    kind="bar",
    color="steelblue"
)

plt.title("Quantidade de produtos por marca")
plt.xlabel("Marca")
plt.ylabel("Quantidade")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()
plt.savefig("graficos/produtos_por_marca.png")
plt.close()

# Gráfico 2 - Açúcares
acucares = dados.dropna(
    subset=["nome", "acucares_100g"]
)

plt.figure(figsize=(12, 8))

plt.barh(
    acucares["nome"],
    acucares["acucares_100g"],
    color="orange"
)

plt.title("Comparação de açúcares")
plt.xlabel("Açúcares (g por 100 g)")
plt.tight_layout()
plt.savefig("graficos/comparacao_acucares.png")
plt.close()

# Gráfico 3 - Proteínas
proteinas = dados.dropna(
    subset=["nome", "proteinas_100g"]
)

plt.figure(figsize=(12, 8))

plt.barh(
    proteinas["nome"],
    proteinas["proteinas_100g"],
    color="seagreen"
)

plt.title("Comparação de proteínas")
plt.xlabel("Proteínas (g por 100 g)")
plt.tight_layout()
plt.savefig("graficos/comparacao_proteinas.png")
plt.close()

# Gráfico 4 - Completude dos dados
completude = dados.notna().mean() * 100

plt.figure(figsize=(12, 8))

completude.sort_values().plot(
    kind="barh",
    color="teal"
)

plt.title("Completude dos campos da base")
plt.xlabel("Registros preenchidos (%)")
plt.xlim(0, 100)
plt.tight_layout()
plt.savefig("graficos/completude_dados.png")
plt.close()

print("\nGráficos gerados com sucesso!")
