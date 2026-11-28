from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query

from app.services import consolidacao

router = APIRouter(prefix="/bases", tags=["Bases consolidadas"])
Base = Literal["ciencia", "consumo", "catalogo", "mercado", "avaliacoes"]
Limite = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=2**63 - 1)]


@router.get("/resumo", summary="Versão, cobertura e política de exposição")
def resumo():
    try:
        _, manifesto = consolidacao.carregar()
    except consolidacao.ConsolidacaoIndisponivel as erro:
        raise HTTPException(503, "Distribuição consolidada indisponível.") from erro
    return manifesto


@router.get("/{base}", summary="Lista registros ou agregados da base validada")
def consultar(
    base: Base,
    estudo: Annotated[int | None, Query(ge=1, le=2**63 - 1)] = None,
    unidade: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    codigo_usda: Annotated[int | None, Query(ge=1, le=99999999)] = None,
    categoria: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    marca: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    limite: Limite = 30,
    offset: Offset = 0,
):
    filtros = {"estudo": estudo, "unidade": unidade, "codigo_usda": codigo_usda,
               "categoria": categoria, "marca": marca}
    invalidos = [k for k, v in filtros.items() if v is not None and k not in consolidacao.FILTROS[base]]
    if invalidos:
        raise HTTPException(422, f"Filtros indisponíveis para {base}: {', '.join(invalidos)}")
    try:
        return consolidacao.consultar(base, filtros, limite, offset)
    except consolidacao.ConsolidacaoIndisponivel as erro:
        raise HTTPException(503, "Distribuição consolidada indisponível.") from erro
