import argparse
import csv
import json
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell

from app.models.produto import Produto
from app.services.estatisticas import painel_estatistico
from scripts.migrar_banco_v2 import CAMPOS, CSV, converter, importar
from scripts.snapshots import calcular_sha256

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "data/processed/curada_v2_1"
NOME = "base_curada_v2_1"
REVISAO = "2026-11-26"
CORRECOES = (
    (
        "7898571520552", "calcio_100g", "80", "0.080", "80 mg de cálcio por 100 g",
        "https://images.openfoodfacts.org/images/products/789/857/152/0552/nutrition_en.9.full.jpg",
    ),
    (
        "7891000244265", "sodio_100g", "19.6", "0.049", "49 mg de sódio por 100 g",
        "https://images.openfoodfacts.org/images/products/789/100/024/4265/nutrition_pt.16.full.jpg",
    ),
)


def carregar(origem):
    with origem.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        campos = leitor.fieldnames or []
        registros = list(leitor)
    codigos = {linha["codigo_barras"] for linha in registros}
    if len(campos) != 90 or set(campos) != set(CAMPOS):
        raise ValueError("A referência deve conter os 90 campos da base v2.0.")
    if len(registros) != 298 or len(codigos) != 298 or not all(codigos):
        raise ValueError("A referência deve conter 298 códigos de barras únicos.")
    if any(linha["versao_base"] != "2.0" for linha in registros):
        raise ValueError("A referência deve ser a base consolidada v2.0.")
    return campos, registros


def curar(registros):
    curados = {linha["codigo_barras"]: {**linha, "versao_base": "2.1"} for linha in registros}
    auditoria = []
    for codigo, campo, original, validado, leitura, fonte in CORRECOES:
        linha = curados[codigo]
        if (
            linha[campo] != ""
            or float(linha[f"{campo}_original"]) != float(original)
            or linha["status_validacao_nutricional"] != "Revisao necessaria"
        ):
            raise ValueError(f"Valor ou estado da referência inesperado em {codigo}/{campo}.")
        linha[campo] = validado
        linha["status_validacao_nutricional"] = "Validado por rotulo"
        linha["observacao_nutricional"] = f"Rotulo: {leitura}. Original preservado. Revisao em {REVISAO}."
        auditoria.append({
            "codigo_barras": codigo,
            "campo_corrigido": campo,
            "valor_original": float(original),
            "valor_validado": float(validado),
            "unidade": "g/100 g",
            "fonte_evidencia": fonte,
            "metodo_validacao": f"Leitura visual do rotulo: {leitura}. Conversao de mg para g.",
            "status_revisao": "Validado por rotulo",
            "data_revisao": REVISAO,
        })
    return list(curados.values()), auditoria


def tipar(linha):
    return {campo: converter(valor, CAMPOS[campo]) for campo, valor in linha.items()}


def comparar(antes, depois):
    def medir(linhas):
        produtos = [Produto(id=i, **tipar(linha)) for i, linha in enumerate(linhas, 1)]
        painel = painel_estatistico(produtos)
        principal = painel_estatistico(
            [produto for produto in produtos if produto.relevancia_pesquisa == "Escopo principal"]
        )
        return {
            "registros": len(produtos),
            "campos": len(CAMPOS),
            "codigos_unicos": len({produto.codigo_barras for produto in produtos}),
            "completude_essencial": painel["completude-detalhada"]["registros"],
            "preenchimento_por_campo": painel["completude-detalhada"]["campos"],
            "nutricao_geral": painel["nutricao"],
            "nutricao_escopo_principal": principal["nutricao"],
            "nutricao_por_categoria": painel["nutricao-por-categoria"],
            "inconsistencias": {
                chave: valor for chave, valor in painel["inconsistencias"].items() if chave != "itens"
            },
            "pendencias": [
                {chave: valor for chave, valor in alerta.items() if chave != "id"}
                for alerta in painel["inconsistencias"]["itens"]
            ],
        }

    alterados = Counter(
        campo for original, curado in zip(antes, depois, strict=True)
        for campo in original if original[campo] != curado[campo]
    )
    return {"v2.0": medir(antes), "v2.1": medir(depois), "celulas_alteradas_por_campo": dict(alterados)}


def gravar_csv(arquivo, campos, registros):
    with arquivo.open("w", encoding="utf-8-sig", newline="") as destino:
        escritor = csv.DictWriter(destino, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(registros)


def gravar_json(arquivo, dados):
    arquivo.write_text(json.dumps(dados, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def gravar_xlsx(arquivo, campos, registros, auditoria=()):
    livro = Workbook(write_only=True)
    abas = [("Produtos", campos, registros)]
    if auditoria:
        abas.append(("Correções", list(auditoria[0]), auditoria))
    for nome, cabecalho, linhas in abas:
        aba = livro.create_sheet(nome)
        aba.freeze_panes = "B2"
        aba.append(cabecalho)
        for linha in linhas:
            valores = []
            for campo in cabecalho:
                valor = linha[campo]
                if isinstance(valor, str):
                    celula = WriteOnlyCell(aba, value=valor)
                    celula.data_type = "s"
                    valores.append(celula)
                else:
                    valores.append(valor)
            aba.append(valores)
    livro.save(arquivo)
    livro.close()


def exportar(origem, saida):
    if saida.exists():
        raise FileExistsError(f"Escolha um diretório novo: {saida}")
    campos, antes = carregar(origem)
    depois, auditoria = curar(antes)
    comparacao = comparar(antes, depois)
    registros = [tipar(linha) for linha in depois]
    saida.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=saida.parent, prefix=".curadoria-") as temporario:
        pacote = Path(temporario) / "pacote"
        pacote.mkdir()
        gravar_csv(pacote / f"{NOME}.csv", campos, depois)
        gravar_json(pacote / f"{NOME}.json", registros)
        gravar_xlsx(pacote / f"{NOME}.xlsx", campos, registros, auditoria)
        gravar_csv(pacote / "correcoes_v2_1.csv", list(auditoria[0]), auditoria)
        gravar_json(pacote / "comparacao_v2_0_v2_1.json", comparacao)
        gravar_json(pacote / "manifesto_v2_1.json", {
            "versao": "2.1",
            "fonte_dados": "Open Food Facts",
            "licenca": "ODbL",
            "referencia": {"arquivo": origem.name, "sha256": calcular_sha256(origem)},
            "arquivos": {f.name: calcular_sha256(f) for f in sorted(pacote.iterdir())},
        })
        pacote.rename(saida)
    return comparacao


def importar_copia(origem, csv_curado, destino):
    if destino.exists():
        raise FileExistsError(f"Escolha um banco de destino novo: {destino}")
    with tempfile.TemporaryDirectory(dir=destino.parent, prefix=".sqlite-curado-") as temporario:
        copia = Path(temporario) / destino.name
        uri = f"{origem.resolve().as_uri()}?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as anterior, closing(sqlite3.connect(copia)) as db:
            ids_antes = dict(anterior.execute("SELECT codigo_barras, id FROM produtos"))
            anterior.backup(db)
        importar(csv_curado, copia)
        with closing(sqlite3.connect(copia)) as db:
            ids_depois = dict(db.execute("SELECT codigo_barras, id FROM produtos"))
            integridade = db.execute("PRAGMA integrity_check").fetchall()
        if ids_antes != ids_depois or len(ids_depois) != 298 or integridade != [("ok",)]:
            raise ValueError("A cópia curada não preservou os 298 identificadores ou a integridade.")
        # Publica a cópia verificada sem substituir um banco que já exista.
        destino.hardlink_to(copia)


def main():
    parser = argparse.ArgumentParser(description="Exporta a base curada v2.1 em um diretório novo.")
    parser.add_argument("--origem", type=Path, default=CSV)
    parser.add_argument("--saida", type=Path, default=SAIDA)
    parser.add_argument("--banco-origem", type=Path, help="SQLite de referência para criar uma cópia curada.")
    args = parser.parse_args()
    exportar(args.origem, args.saida)
    if args.banco_origem:
        importar_copia(
            args.banco_origem, args.saida / f"{NOME}.csv", args.saida / "biodessert_v2_1.db"
        )
    print(f"Base curada v2.1 em {args.saida}")


if __name__ == "__main__":
    main()
