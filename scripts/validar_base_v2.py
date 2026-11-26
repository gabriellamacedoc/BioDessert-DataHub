from pathlib import Path

import pandas as pd

LIMITE_TRIAGEM = 2
CAMPOS_TRIADOS = ("calcio_100g", "sodio_100g")


def validar(pasta):
    tabela = pd.read_csv(pasta / "base_tratada_v2.csv", dtype={"codigo_barras": str})
    tabela["status_validacao_nutricional"] = "Sem alertas na triagem"
    tabela["observacao_nutricional"] = pd.Series(None, index=tabela.index, dtype="object")
    ocorrencias = []
    metadados = ["codigo_barras", "nome", "marca", "url_produto"]
    for campo in CAMPOS_TRIADOS:
        tabela[f"{campo}_original"] = tabela[campo]
    for indice, registro in tabela.iterrows():
        observacoes = []
        for campo in CAMPOS_TRIADOS:
            valor = registro[campo]
            if pd.notna(valor) and valor > LIMITE_TRIAGEM:
                ocorrencias.append({
                    **registro[metadados].to_dict(),
                    "campo": campo,
                    "valor_original": valor,
                    "limite_triagem": LIMITE_TRIAGEM,
                })
                observacoes.append(f"{campo}: valor original {valor}; verificar unidade")
                tabela.at[indice, campo] = None
        if observacoes:
            tabela.at[indice, "status_validacao_nutricional"] = "Revisao necessaria"
            tabela.at[indice, "observacao_nutricional"] = "; ".join(observacoes)

    nome = pasta / "base_validada_v2"
    tabela.to_csv(nome.with_suffix(".csv"), index=False, encoding="utf-8-sig")
    tabela.to_excel(nome.with_suffix(".xlsx"), index=False)
    tabela.to_json(nome.with_suffix(".json"), orient="records", force_ascii=False, indent=2)
    pd.DataFrame(
        ocorrencias,
        columns=["codigo_barras", "nome", "marca", "campo", "valor_original", "limite_triagem", "url_produto"],
    ).to_csv(pasta / "inconsistencias_v2.csv", index=False, encoding="utf-8-sig")
    print(f"{len(ocorrencias)} valores de cálcio e sódio sinalizados.")


if __name__ == "__main__":
    validar(Path("data/processed"))
