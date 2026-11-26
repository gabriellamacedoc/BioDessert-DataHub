from collections import Counter, defaultdict
from math import isfinite
from statistics import mean, median

from sqlalchemy import select

from app.models.produto import Produto
from app.services.filtros import filtros_recorte

NUTRIENTES = {
    coluna.name: "kcal/100 g" if coluna.name == "energia_kcal_100g" else "g/100 g"
    for coluna in Produto.__table__.columns
    if coluna.name.endswith("_100g")
}

FREQUENCIAS = {
    "categorias": ("categoria_final",),
    "relevancia": ("relevancia_pesquisa",),
    "ranking-marcas": ("marca_padronizada",),
    "sabores": ("sabores_padronizados",),
    "ingredientes-identificados": ("ingredientes_tags",),
    "adocantes": ("tipos_adocantes",),
    "microrganismos": ("microrganismos_identificados",),
    "prebioticos": ("ingredientes_potencial_prebiotico",),
    "alergenicos": ("alergenicos_tags", "alergenicos"),
    "qualidade": ("qualidade_registro",),
}

LISTAS = {
    "sabores", "ingredientes-identificados", "adocantes",
    "microrganismos", "prebioticos", "alergenicos",
}

ALEGACOES = (
    "sem_lactose", "sem_adicao_acucar", "zero_acucar", "alto_teor_proteico",
    "organico", "sem_gluten", "alegacao_probiotica",
)

ORIGINAIS = {
    "calcio_100g": "calcio_100g_original",
    "sodio_100g": "sodio_100g_original",
    "acucares_adicionados_100g": "acucares_adicionados_100g_original",
}


def listar_versoes_dados(db):
    campo = Produto.versao_base
    consulta = select(campo).where(campo.isnot(None), campo != "").distinct().order_by(campo)
    return list(db.scalars(consulta))


def selecionar_produtos(db, relevancia=None, categoria_final=None):
    consulta = select(Produto).where(*filtros_recorte(Produto, relevancia, categoria_final))
    return list(db.scalars(consulta.order_by(Produto.id)))


def frequencia(produtos, campos, lista=False):
    contagem = Counter()
    validos = 0
    for produto in produtos:
        texto = next(
            (getattr(produto, campo).strip() for campo in campos
             if (getattr(produto, campo) or "").strip()),
            "",
        )
        valores = {
            termo.strip() for termo in (texto.split(",") if lista else [texto])
            if termo.strip()
        }
        validos += bool(valores)
        contagem.update(valores)
    return {
        "validos": validos,
        "ausentes": len(produtos) - validos,
        "itens": [
            {"valor": valor, "quantidade": quantidade}
            for valor, quantidade in sorted(contagem.items(), key=lambda x: (-x[1], x[0]))
        ],
    }


def medidas(valores, total):
    dados = [valor for valor in valores if valor is not None and isfinite(valor)]
    return {
        "validos": len(dados),
        "ausentes": total - len(dados),
        "media": mean(dados) if dados else None,
        "mediana": median(dados) if dados else None,
        "minimo": min(dados) if dados else None,
        "maximo": max(dados) if dados else None,
    }


def nutricao(produtos):
    return {
        campo: {
            "unidade": unidade,
            **medidas((getattr(produto, campo) for produto in produtos), len(produtos)),
        }
        for campo, unidade in NUTRIENTES.items()
    }


def painel_estatistico(produtos):
    grupos = defaultdict(list)
    for produto in produtos:
        grupos[produto.categoria_final].append(produto)
    inconsistencias = [
        {
            "id": produto.id,
            "codigo_barras": produto.codigo_barras,
            "campo": campo,
            "valor_original": getattr(produto, original),
        }
        for produto in produtos
        for campo, original in ORIGINAIS.items()
        if getattr(produto, original) is not None and getattr(produto, campo) is None
    ]
    return {
        "total_produtos": len(produtos),
        **{
            secao: frequencia(produtos, campos, secao in LISTAS)
            for secao, campos in FREQUENCIAS.items()
        },
        "nutricao": nutricao(produtos),
        "nutricao-por-categoria": [
            {"categoria_final": categoria, "total_produtos": len(grupo), "nutrientes": nutricao(grupo)}
            for categoria, grupo in sorted(grupos.items(), key=lambda item: item[0] or "")
        ],
        "alegacoes": {campo: frequencia(produtos, (campo,)) for campo in ALEGACOES},
        "completude-detalhada": {
            "registros": medidas((produto.completude for produto in produtos), len(produtos)),
            "campos": {
                coluna.name: {
                    "preenchidos": preenchidos,
                    "ausentes": len(produtos) - preenchidos,
                    "percentual": round(preenchidos / len(produtos) * 100, 2) if produtos else None,
                }
                for coluna in Produto.__table__.columns if coluna.name != "id"
                for preenchidos in [sum(getattr(produto, coluna.name) is not None for produto in produtos)]
            },
        },
        "inconsistencias": {
            "valores_sinalizados": len(inconsistencias),
            "produtos_sinalizados": len({item["id"] for item in inconsistencias}),
            "status": frequencia(produtos, ("status_validacao_nutricional",)),
            "itens": inconsistencias,
        },
    }
