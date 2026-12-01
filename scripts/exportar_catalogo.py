"""Recalcula e exporta o dicionário completo para a área local ignorada pelo Git."""
import csv
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.catalogo.modelos import FiltrosCatalogo, ResumoCatalogo, Variavel
from app.catalogo.servico import consultar_catalogo

DESTINO = Path(__file__).resolve().parents[1] / "data" / "dicionario_unificado.csv"


def exportar(destino: Path = DESTINO) -> ResumoCatalogo:
    catalogo = consultar_catalogo("local", FiltrosCatalogo())
    with NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="",
                            dir=destino.parent, delete_on_close=False) as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(Variavel.model_fields))
        escritor.writeheader()
        for campo in catalogo.variaveis:
            linha = campo.model_dump(mode="json")
            linha["categorias_ausencia"] = json.dumps(linha["categorias_ausencia"], ensure_ascii=False)
            escritor.writerow(linha)
        arquivo.close()
        Path(arquivo.name).replace(destino)
    return catalogo.resumo


if __name__ == "__main__":
    resumo = exportar()
    print(f"{resumo.campos} campos exportados para {DESTINO}")
    print(resumo.model_dump_json(indent=2))
