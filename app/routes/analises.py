from app.routes.evidencias import consultar_evidencias
from app.services.evidencias import DOI
from app.services.filtros import normalizar_texto
from typing import Literal


from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.produto import Produto

from app.services.estatisticas import frequencia, painel_estatistico, selecionar_produtos

SecaoEstatistica = Literal[
    "categorias", "relevancia", "ranking-marcas", "sabores",
    "ingredientes-identificados", "adocantes", "microrganismos", "prebioticos",
    "alergenicos", "qualidade", "nutricao", "nutricao-por-categoria",
    "alegacoes", "completude-detalhada", "inconsistencias",
]

router = APIRouter(
    prefix="/analises",
    tags=["Análises"]
)


# Estatísticas gerais
@router.get("/resumo")
def resumo(db: Session = Depends(get_db)):

    return {
        "total_produtos": db.query(Produto).count(),

        "total_campos_marca_distintos": db.query(
            func.count(func.distinct(Produto.marca))
        ).scalar(),

        "media_acucares_100g": db.query(
            func.avg(Produto.acucares_100g)
        ).scalar(),

        "media_proteinas_100g": db.query(
            func.avg(Produto.proteinas_100g)
        ).scalar(),

        "media_gorduras_100g": db.query(
            func.avg(Produto.gorduras_100g)
        ).scalar(),

        "fonte": "Open Food Facts"
    }


# Listar marcas
@router.get("/marcas")
def listar_marcas(db: Session = Depends(get_db)):

    resultados = db.query(
        Produto.marca,
        func.count(Produto.id)
    ).filter(
        Produto.marca.isnot(None)
    ).group_by(
        Produto.marca
    ).all()

    return [
        {
            "marca": marca,
            "quantidade": quantidade
        }
        for marca, quantidade in resultados
    ]


# Consultar ingredientes dos produtos
@router.get("/ingredientes")
def listar_ingredientes(db: Session = Depends(get_db)):

    produtos = db.query(Produto).filter(
        Produto.ingredientes.isnot(None)
    ).all()

    return [
        {
            "id": produto.id,
            "produto": produto.nome,
            "ingredientes": produto.ingredientes
        }
        for produto in produtos
    ]


# Analisar dados ausentes
@router.get("/completude")
def completude(db: Session = Depends(get_db)):

    total = db.query(Produto).count()

    campos = [
        "nome",
        "marca",
        "ingredientes",
        "alergenicos",
        "proteinas_100g",
        "acucares_100g",
        "gorduras_100g",
        "energia_kcal_100g",
        "selos"
    ]

    resultados = []

    for campo in campos:

        coluna = getattr(Produto, campo)

        preenchidos = db.query(Produto).filter(
            coluna.isnot(None)
        ).count()

        percentual = (
            preenchidos / total * 100
            if total else 0
        )

        resultados.append({
            "campo": campo,
            "preenchidos": preenchidos,
            "ausentes": total - preenchidos,
            "percentual": round(percentual, 2)
        })

    return resultados


@router.get("/estatisticas")
def estatisticas(
    relevancia: str | None = None,
    categoria_final: str | None = None,
    db: Session = Depends(get_db),
):
    return painel_estatistico(selecionar_produtos(db, relevancia, categoria_final))


@router.get("/estatisticas/{secao}")
def secao_estatistica(
    secao: SecaoEstatistica,
    relevancia: str | None = None,
    categoria_final: str | None = None,
    db: Session = Depends(get_db),
):
    painel = estatisticas(relevancia, categoria_final, db)
    return {"total_produtos": painel["total_produtos"], secao: painel[secao]}


@router.get("/comparacao-sabores")
def comparar_sabores(db: Session = Depends(get_db)):
    mencoes = consultar_evidencias()["preferencias_sabores"]
    catalogo = painel_estatistico(selecionar_produtos(db, "Escopo principal"))
    sabores = catalogo["sabores"]
    contagens = {normalizar_texto(item["valor"]): item["quantidade"] for item in sabores["itens"]}
    return {
        "estudo_doi": DOI,
        "escopo": "Escopo principal",
        "total_produtos": catalogo["total_produtos"],
        "produtos_com_sabor": sabores["validos"],
        "produtos_sem_sabor": sabores["ausentes"],
        "catalogo": sabores["itens"],
        "itens": [
            {**item, "produtos_com_sabor_identificado": contagens.get(normalizar_texto(item["variavel"]), 0)}
            for item in mencoes
        ],
        "nota": "Menções do estudo e produtos cadastrados têm unidades distintas. O cruzamento usa o nome normalizado do sabor. Zero significa nenhum registro identificado por esse nome no recorte. As contagens não medem demanda comercial ou participação de mercado.",
    }


@router.get("/comparacao-ingredientes")
def comparar_ingredientes(db: Session = Depends(get_db)):
    preferencias = consultar_evidencias()["ingredientes_funcionais_preferidos"]
    produtos = selecionar_produtos(db, "Escopo principal")
    painel = painel_estatistico(produtos)
    return {
        "estudo_doi": DOI,
        "escopo": "Escopo principal",
        "total_produtos": len(produtos),
        "preferencias": preferencias,
        "catalogo": {
            "microrganismos_identificados": painel["microrganismos"],
            "potenciais_prebioticos": painel["prebioticos"],
            "alegacoes_probioticas": painel["alegacoes"]["alegacao_probiotica"],
            "texturas_identificadas": frequencia(produtos, ("textura_mencionada",), lista=True),
            "acucares_totais": painel["nutricao"]["acucares_100g"],
            "acucares_adicionados": painel["nutricao"]["acucares_adicionados_100g"],
        },
        "nota": "Menção a microrganismo, alegação probiótica e benefício comprovado são evidências distintas. As categorias amplas do estudo não têm correspondência direta garantida com as variáveis rotuladas.",
    }
