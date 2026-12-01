from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.catalogo.modelos import FiltrosCatalogo, RespostaCatalogo
from app.catalogo.servico import consultar_catalogo
from app.parametros import sem_repetidos

router = APIRouter(tags=["Dicionário de variáveis"])


@router.get(
    "/dicionario",
    response_model=RespostaCatalogo,
    dependencies=[Depends(sem_repetidos)],
    summary="Consultar o catálogo unificado de variáveis",
    description=(
        "Filtra por base, nome técnico da tabela, dimensão temática ou prioridade. "
        "O resumo descreve apenas os campos selecionados no modo atual. "
        "O modo público oferece somente o catálogo agregado de Freire. "
        "Filtros sem resultados retornam um resumo vazio. "
        "Textos vazios e nulos contam como ausentes. Zeros numéricos são valores preenchidos."
    ),
    responses={422: {"description": "Filtro desconhecido, repetido ou inválido"},
               503: {"description": "Banco necessário para a consulta indisponível ou incompatível"}},
)
def dicionario(request: Request, filtros: Annotated[FiltrosCatalogo, Query()]) -> RespostaCatalogo:
    return consultar_catalogo(request.app.state.modo, filtros)
