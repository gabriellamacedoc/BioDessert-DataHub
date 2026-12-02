from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.freire import servico
from app.freire.modelos import (
    AplicacoesProduto, CatalogoIndicadores, Dimensao, FiltrosEvidencias, FiltrosMedida, FiltrosSabores,
    ListaEvidencias, Qualidade, ResumoPesquisa,
)
from app.parametros import sem_parametros, sem_repetidos
from app.services.evidencias import EvidenciasIndisponiveis, ler_evidencias

router = APIRouter(
    prefix="/freire", tags=["Freire — camada analítica local"],
    responses={503: {"description": "Acervo científico indisponível para leitura"}},
)
SemParametros = [Depends(sem_parametros)]
SemRepetidos = [Depends(sem_repetidos)]


def carregar():
    try:
        return ler_evidencias()
    except EvidenciasIndisponiveis as erro:
        raise HTTPException(503, "Resultados de Freire indisponíveis.") from erro


Acervo = Annotated[dict, Depends(carregar)]
Filtros = Annotated[FiltrosMedida, Query()]


@router.get("/resumo", dependencies=SemParametros, summary="Contexto científico e composição do acervo")
def resumo(acervo: Acervo) -> ResumoPesquisa:
    return servico.resumir(acervo)


@router.get("/evidencias", dependencies=SemRepetidos, summary="Consultar as fichas por dimensão e medida")
def evidencias(acervo: Acervo, filtros: Annotated[FiltrosEvidencias, Query()]) -> ListaEvidencias:
    return servico.listar(acervo, filtros, filtros.dimensao)


@router.get("/sabores", dependencies=SemRepetidos, summary="Menções de sabores na tabela publicada")
def sabores(acervo: Acervo, filtros: Annotated[FiltrosSabores, Query()]) -> ListaEvidencias:
    return servico.listar(acervo, filtros, Dimensao.SABORES, filtros.ordem)


@router.get("/ingredientes-funcionais", dependencies=SemRepetidos, summary="Escolhas de ingredientes funcionais")
def ingredientes(acervo: Acervo, filtros: Filtros) -> ListaEvidencias:
    return servico.listar(acervo, filtros, Dimensao.INGREDIENTES)


@router.get("/motivacoes", dependencies=SemRepetidos, summary="Motivações declaradas e origem das contagens")
def motivacoes(acervo: Acervo, filtros: Filtros) -> ListaEvidencias:
    return servico.listar(acervo, filtros, Dimensao.MOTIVACOES)


@router.get("/barreiras", dependencies=SemRepetidos, summary="Barreiras declaradas e origem das contagens")
def barreiras(acervo: Acervo, filtros: Filtros) -> ListaEvidencias:
    return servico.listar(acervo, filtros, Dimensao.BARREIRAS)


@router.get("/habitos", dependencies=SemRepetidos, summary="Hábitos declarados separados por versão publicada")
def habitos(acervo: Acervo, filtros: Filtros) -> ListaEvidencias:
    return servico.listar(acervo, filtros, Dimensao.HABITOS)


@router.get("/perfil-demografico", dependencies=SemRepetidos, summary="Composição da amostra por categoria demográfica")
def perfil(acervo: Acervo, filtros: Filtros) -> ListaEvidencias:
    return servico.listar(acervo, filtros, Dimensao.PERFIL)


@router.get("/classes-tematicas", dependencies=SemRepetidos, summary="Classes e participação no corpus textual")
def classes(acervo: Acervo, filtros: Filtros) -> ListaEvidencias:
    return servico.listar(acervo, filtros, Dimensao.CLASSES)


@router.get("/qualidade", dependencies=SemParametros, summary="Estados de validação e versões em conflito")
def qualidade(acervo: Acervo) -> Qualidade:
    return servico.qualidade(acervo)


@router.get("/aplicacoes", dependencies=SemParametros, summary="Hipóteses de produto vinculadas às evidências")
def aplicacoes(acervo: Acervo) -> AplicacoesProduto:
    return servico.aplicacoes(acervo)


@router.get("/indicadores", dependencies=SemParametros, summary="Vínculos entre indicadores derivados e colunas originais")
def indicadores() -> CatalogoIndicadores:
    return servico.catalogo_indicadores()
