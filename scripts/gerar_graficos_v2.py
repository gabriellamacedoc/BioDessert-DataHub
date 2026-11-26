import argparse
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from app.database import SessionLocal
from app.services.estatisticas import listar_versoes_dados, painel_estatistico, selecionar_produtos

RAIZ = Path(__file__).resolve().parents[1]
GRAFICOS = {
    "categorias": "Categorias finais",
    "ranking-marcas": "Marcas padronizadas",
    "sabores": "Sabores identificados",
    "ingredientes-identificados": "Ingredientes com tags",
    "adocantes": "Adoçantes identificados",
    "microrganismos": "Microrganismos identificados",
    "prebioticos": "Ingredientes com potencial prebiótico",
    "alergenicos": "Alergênicos",
    "qualidade": "Qualidade dos registros",
}


def salvar_barras(pasta, arquivo, titulo, nomes, valores, unidade, subtitulo):
    fig, eixo = plt.subplots(figsize=(10, max(3, len(nomes) * 0.48 + 1.8)), layout="constrained")
    fig.suptitle(titulo, fontsize=16, fontweight="bold")
    eixo.set_title(subtitulo, loc="left", fontsize=9)
    eixo.spines[["top", "right"]].set_visible(False)
    eixo.set_axisbelow(True)
    eixo.grid(axis="x", alpha=0.2)
    if nomes:
        barras = eixo.barh(nomes, valores, color="#00766d")
        eixo.invert_yaxis()
        eixo.bar_label(barras, fmt="%.3g", padding=5)
        eixo.margins(x=0.15)
    else:
        eixo.text(0.5, 0.5, "Sem dados neste recorte", ha="center", transform=eixo.transAxes)
    eixo.set_xlabel(unidade)
    fig.savefig(pasta / f"{arquivo}.png", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Gera figuras estáticas a partir do banco de produtos.")
    parser.add_argument("--relevancia")
    parser.add_argument("--categoria-final")
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    with SessionLocal() as db:
        versoes = listar_versoes_dados(db)
        painel = painel_estatistico(selecionar_produtos(db, args.relevancia, args.categoria_final))

    identificacao = ", ".join(f"v{versao}" for versao in versoes) or "versão indisponível"
    nome_pasta = re.sub(r"[^A-Za-z0-9]+", "_", identificacao).strip("_")
    saida = args.saida or RAIZ / "graficos" / nome_pasta
    saida.mkdir(parents=True, exist_ok=True)
    recorte = " / ".join(filter(None, (args.relevancia, args.categoria_final))) or "Base completa"
    fonte = f"Open Food Facts · {identificacao} · {recorte}"
    for secao, titulo in GRAFICOS.items():
        dados = painel[secao]
        itens = dados["itens"][:12]
        exibicao = " · 12 mais frequentes" if len(dados["itens"]) > len(itens) else ""
        salvar_barras(
            saida, secao, titulo,
            [item["valor"] for item in itens], [item["quantidade"] for item in itens],
            "Produtos", f"{fonte} · n = {dados['validos']} com informação{exibicao}",
        )
    nutrientes = (
        ("proteinas_100g", "Proteínas médias por categoria"),
        ("acucares_100g", "Açúcares totais médios por categoria"),
        ("calcio_100g", "Cálcio médio por categoria"),
        ("sodio_100g", "Sódio médio por categoria"),
    )
    for campo, titulo in nutrientes:
        grupos = [
            (grupo["categoria_final"] or "Sem categoria", grupo["nutrientes"][campo])
            for grupo in painel["nutricao-por-categoria"] if grupo["nutrientes"][campo]["validos"]
        ]
        salvar_barras(
            saida, campo, titulo,
            [f"{categoria} (n={dados['validos']})" for categoria, dados in grupos],
            [dados["media"] for _, dados in grupos], "g/100 g", fonte,
        )
    campos = painel["completude-detalhada"]["campos"]
    campos_essenciais = {
        "nome": "Nome", "marca": "Marca", "categoria": "Categoria",
        "ingredientes": "Ingredientes", "quantidade": "Quantidade",
        "energia_kcal_100g": "Energia", "proteinas_100g": "Proteínas",
        "acucares_100g": "Açúcares totais", "gorduras_100g": "Gorduras",
    }
    preenchidos = [
        (rotulo, campos[campo]["percentual"])
        for campo, rotulo in campos_essenciais.items() if campos[campo]["percentual"] is not None
    ]
    salvar_barras(
        saida, "completude-essenciais", "Preenchimento dos campos essenciais",
        [rotulo for rotulo, _ in preenchidos], [valor for _, valor in preenchidos],
        "Produtos com informação (%)", f"{fonte} · n = {painel['total_produtos']} produtos",
    )
    print(f"{len(GRAFICOS) + len(nutrientes) + 1} figuras geradas em {saida}")


if __name__ == "__main__":
    main()
