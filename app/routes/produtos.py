from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.produto import Produto
from app.schemas.produto import ProdutoResponse
from app.services.filtros import filtro_textual, filtros_recorte

router = APIRouter(
    prefix="/produtos",
    tags=["Produtos"]
)


@router.get("/", response_model=list[ProdutoResponse])
def listar_produtos(

    nome: Optional[str] = None,
    marca: Optional[str] = None,
    categoria: Optional[str] = None,
    categoria_final: Optional[str] = None,
    ingrediente: Optional[str] = None,
    sabor: Optional[str] = None,
    textura: Optional[str] = None,

    proteina_min: Optional[float] = Query(None, ge=0, allow_inf_nan=False),
    acucar_max: Optional[float] = Query(None, ge=0, allow_inf_nan=False),
    acucar_adicionado_max: Optional[float] = Query(None, ge=0, allow_inf_nan=False),
    gordura_max: Optional[float] = Query(None, ge=0, allow_inf_nan=False),
    fibra_min: Optional[float] = Query(None, ge=0, allow_inf_nan=False),
    calorias_max: Optional[float] = Query(None, ge=0, allow_inf_nan=False),

    microrganismo: Optional[str] = None,
    prebiotico: Optional[str] = None,
    adocante: Optional[str] = None,
    sem_lactose: Optional[bool] = None,
    alegacao_probiotica: Optional[bool] = None,

    relevancia: Optional[str] = None,
    qualidade: Optional[str] = None,
    completude_min: Optional[float] = Query(
        None, ge=0, le=100, allow_inf_nan=False
    ),
    validacao: Optional[str] = None,

    limite: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0, le=2**63 - 1),

    db: Session = Depends(get_db)
):

    consulta = db.query(Produto)

    filtros_textuais = [
        (nome, Produto.nome),
        (marca, Produto.marca_padronizada),
        (categoria, Produto.categoria),
        (ingrediente, Produto.ingredientes),
        (sabor, Produto.sabores_padronizados),
        (textura, Produto.textura_mencionada),
        (microrganismo, Produto.microrganismos_identificados),
        (prebiotico, Produto.ingredientes_potencial_prebiotico),
        (adocante, Produto.tipos_adocantes)
    ]

    consulta = consulta.filter(*filtros_recorte(Produto, relevancia, categoria_final))
    for valor, coluna in filtros_textuais:
        filtro = filtro_textual(coluna, valor, parcial=True)
        if filtro is not None:
            consulta = consulta.filter(filtro)

    for valor, coluna in (
        (qualidade, Produto.qualidade_registro),
        (validacao, Produto.status_validacao_nutricional),
    ):
        filtro = filtro_textual(coluna, valor)
        if filtro is not None:
            consulta = consulta.filter(filtro)

    if proteina_min is not None:
        consulta = consulta.filter(
            Produto.proteinas_100g >= proteina_min
        )

    if acucar_max is not None:
        consulta = consulta.filter(
            Produto.acucares_100g <= acucar_max
        )

    if acucar_adicionado_max is not None:
        consulta = consulta.filter(
            Produto.acucares_adicionados_100g
            <= acucar_adicionado_max
        )

    if gordura_max is not None:
        consulta = consulta.filter(
            Produto.gorduras_100g <= gordura_max
        )

    if fibra_min is not None:
        consulta = consulta.filter(
            Produto.fibras_100g >= fibra_min
        )

    if calorias_max is not None:
        consulta = consulta.filter(
            Produto.energia_kcal_100g <= calorias_max
        )

    if completude_min is not None:
        consulta = consulta.filter(
            Produto.completude >= completude_min
        )

    if sem_lactose is not None:

        if sem_lactose:
            consulta = consulta.filter(
                Produto.sem_lactose == "Menção identificada"
            )
        else:
            consulta = consulta.filter(
                Produto.sem_lactose == "Não identificada"
            )

    if alegacao_probiotica is not None:

        if alegacao_probiotica:
            consulta = consulta.filter(
                Produto.alegacao_probiotica
                == "Mencao identificada"
            )
        else:
            consulta = consulta.filter(
                Produto.alegacao_probiotica
                == "Nao identificada"
            )

    return (
        consulta.order_by(Produto.id)
        .offset(offset)
        .limit(limite)
        .all()
    )


@router.get(
    "/codigo/{codigo_barras}",
    response_model=ProdutoResponse
)
def buscar_codigo(
    codigo_barras: str,
    db: Session = Depends(get_db)
):

    produto = db.query(Produto).filter(
        Produto.codigo_barras == codigo_barras
    ).first()

    if not produto:
        raise HTTPException(
            status_code=404,
            detail="Produto não encontrado"
        )

    return produto


@router.get("/{id}", response_model=ProdutoResponse)
def buscar_produto(
    id: int,
    db: Session = Depends(get_db)
):

    produto = db.query(Produto).filter(
        Produto.id == id
    ).first()

    if not produto:
        raise HTTPException(
            status_code=404,
            detail="Produto não encontrado"
        )

    return produto
