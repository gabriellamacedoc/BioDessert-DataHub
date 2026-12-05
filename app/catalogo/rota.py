from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from app.catalogo.modelos import Base, FiltrosCatalogo, RespostaCatalogo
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
def dicionario(request: Request, response: Response, filtros: Annotated[FiltrosCatalogo, Query()]) -> RespostaCatalogo:
    modo = request.app.state.modo
    resultado = consultar_catalogo(modo, filtros)
    if modo == "local":
        if Base.AMAZON in resultado.resumo.por_base:
            response.headers["Cache-Control"] = "no-store"
        destinos = {Base.POF: "/pof/analitica/indicadores", Base.FREIRE: "/freire/indicadores",
                    Base.KOWALSKA: "/kowalska/dicionario", Base.FCQ: "/fcq/dicionario",
                    Base.AMAZON: "/amazon/dicionario"}
        vinculados = [f'<{request.scope.get("root_path", "")}{caminho}>; rel="related"'
                      for base, caminho in destinos.items() if filtros.base in (None, base)]
        response.headers["Link"] = ", ".join(vinculados)
    return resultado
