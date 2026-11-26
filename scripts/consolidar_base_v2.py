import pandas as pd
import re
import unicodedata
from pathlib import Path

PASTA = Path("data/processed")

def normalizar(texto):

    if pd.isna(texto):
        return ""

    texto = str(texto).lower()

    texto = unicodedata.normalize("NFD", texto)

    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )

def classificar(linha):

    nome = normalizar(linha["nome"])
    categoria = normalizar(linha["categoria"])
    tags = normalizar(linha["categorias_tags"])

    anterior = linha["categoria_padronizada"]

    texto = nome + " " + categoria

    if re.search(
        r"requeijao|ricota|ricotta|cream cheese|"
        r"mussarela|mozzarella|parmesao|"
        r"polenguinho|queijo",
        nome
    ):
        return (
            "Queijo ou derivado",
            "Fora do escopo",
            "Identificacao pelo nome"
        )

    if re.search(
        r"fermento quimico|achocolatado em po|"
        r"chocolate granulado",
        nome
    ):
        return (
            "Ingrediente ou produto culinario",
            "Fora do escopo",
            "Identificacao pelo nome"
        )

    if re.search(
        r"ovo de chocolate|chocolate ao leite aerado",
        nome
    ):
        return (
            "Chocolate",
            "Fora do escopo",
            "Identificacao pelo nome"
        )

    if "vegano" in nome and "mousse" in nome:
        return (
            "Sobremesa vegetal",
            "Escopo complementar",
            "Produto comparativo"
        )

    if "brigadeiro de colher" in nome:
        return (
            "Sobremesa - revisar composicao",
            "Revisao manual",
            "Confirmar base lactea"
        )

    if "yakult" in nome or "leite fermentado" in nome:
        return (
            "Leite fermentado",
            "Escopo principal",
            "Identificacao pelo nome"
        )

    if "bebida lactea" in nome:
        return (
            "Bebida lactea",
            "Escopo complementar",
            "Identificacao pelo nome"
        )

    if anterior == "Leite fermentado":
        return ("Leite fermentado", "Escopo principal", "Categoria da fonte")

    if anterior == "Kefir" or "kefir" in nome:
        return (
            "Kefir",
            "Escopo principal",
            "Nome ou categoria"
        )

    if anterior == "Iogurte grego":
        return ("Iogurte grego", "Escopo principal", "Categoria da fonte")

    if anterior == "Iogurte" and (
        re.search(r"grego|grega|greek|griego", texto)
        or "en:greek-yogurts" in tags
    ):
        return (
            "Iogurte grego",
            "Escopo principal",
            "Nome ou categoria"
        )

    if anterior == "Iogurte":
        return (
            "Iogurte",
            "Escopo principal",
            "Categoria da fonte"
        )

    if anterior in {"Sobremesa lactea", "Pudim lacteo"}:
        return (
            "Sobremesa lactea",
            "Escopo principal",
            "Categoria da fonte"
        )

    if "yopro" in nome:
        return (
            "Produto lacteo proteico - revisar",
            "Escopo complementar",
            "Confirmar tipo de produto"
        )

    return (
        "Outros - revisar",
        "Revisao manual",
        "Informacao insuficiente"
    )



def main():
    df = pd.read_csv(
        PASTA / "base_enriquecida_v2.csv",
        dtype={"codigo_barras": str}
    )

    classificacoes = df.apply(
        classificar,
        axis=1,
        result_type="expand"
    )

    classificacoes.columns = [
        "categoria_final",
        "relevancia_pesquisa",
        "evidencia_classificacao"
    ]

    df = pd.concat(
        [df, classificacoes],
        axis=1
    )

    df["versao_base"] = "2.0"

    principal = df[
        df["relevancia_pesquisa"] == "Escopo principal"
    ].copy()

    complementar = df[
        df["relevancia_pesquisa"] == "Escopo complementar"
    ].copy()

    revisao = df[
        df["relevancia_pesquisa"] == "Revisao manual"
    ].copy()

    fora = df[
        df["relevancia_pesquisa"] == "Fora do escopo"
    ].copy()

    df.to_csv(
        PASTA / "base_consolidada_v2.csv",
        index=False,
        encoding="utf-8-sig"
    )

    df.to_json(
        PASTA / "base_consolidada_v2.json",
        orient="records",
        indent=4,
        force_ascii=False
    )

    principal.to_csv(
        PASTA / "base_escopo_principal_v2.csv",
        index=False,
        encoding="utf-8-sig"
    )

    with pd.ExcelWriter(
        PASTA / "base_consolidada_v2.xlsx",
        engine="openpyxl"
    ) as arquivo:

        df.to_excel(
            arquivo,
            sheet_name="Base completa",
            index=False
        )

        principal.to_excel(
            arquivo,
            sheet_name="Escopo principal",
            index=False
        )

        complementar.to_excel(
            arquivo,
            sheet_name="Complementares",
            index=False
        )

        revisao.to_excel(
            arquivo,
            sheet_name="Revisao manual",
            index=False
        )

        fora.to_excel(
            arquivo,
            sheet_name="Fora do escopo",
            index=False
        )

    print("\n=== BIODESSERT DATAHUB ===")
    print("BASE CONSOLIDADA V2")

    print("\nTotal de produtos:", len(df))
    print("Total de campos:", len(df.columns))
    print("Duplicados:", df["codigo_barras"].duplicated().sum())

    print("\n=== RELEVANCIA PARA A PESQUISA ===")
    print(df["relevancia_pesquisa"].value_counts())

    print("\n=== CATEGORIAS FINAIS ===")
    print(df["categoria_final"].value_counts())

    print("\n=== ESCOPO PRINCIPAL ===")
    print("Produtos:", len(principal))
    print(principal["categoria_final"].value_counts())

    print("\n=== PRODUTOS COMPLEMENTARES ===")
    print(complementar[[
        "nome", "categoria_final"
    ]].to_string(index=False))

    print("\n=== REVISAO MANUAL ===")
    print(revisao[[
        "nome", "categoria_final"
    ]].to_string(index=False))

    print("\n=== MEDIAS DO ESCOPO PRINCIPAL ===")

    print(principal[[
        "energia_kcal_100g",
        "proteinas_100g",
        "acucares_100g",
        "acucares_adicionados_100g",
        "gorduras_100g",
        "fibras_100g",
        "calcio_100g",
        "sodio_100g"
    ]].mean().round(4))

    print("\nConsolidacao concluida!")


if __name__ == "__main__":
    main()
