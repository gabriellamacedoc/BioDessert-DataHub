from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.parametros import sem_parametros, sem_repetidos
from app.pof_analitica import catalogo, servico
from app.pof_analitica.modelos import (
    Agrupamento, CatalogoDerivado, Contexto, Geografia, Precisao, RespostaIndicadores, RespostaPerfil,
    RespostaQualidade, Selecao,
)
from app.services import pof

router = APIRouter(prefix="/pof/analitica", tags=["POF — indicadores analíticos locais"],
                   dependencies=[Depends(sem_repetidos)])
Filtro = Annotated[Selecao, Query()]
SemParametros = [Depends(sem_parametros)]
DESCRICAO = (
    "UF, região, situação e faixa definem o domínio de UCs, incluindo as sem registro. "
    "Os demais filtros selecionam os registros usados no numerador. Os valores monetários são mensais, "
    "as proporções são frações e resultados com denominador zero são nulos. Precisão não determinada."
)


@router.get("/resumo-economico", summary="Valor médio e mensal expandido no recorte", description=DESCRICAO)
def resumo(filtros: Filtro) -> RespostaIndicadores:
    with pof.conectar() as db:
        return servico.indicadores(db, filtros, "total")


@router.get("/categorias", summary="Valor e participação das categorias de produto", description=DESCRICAO)
def categorias(filtros: Filtro) -> RespostaIndicadores:
    with pof.conectar() as db:
        return servico.indicadores(db, filtros, "categoria")


@router.get("/produtos", summary="Indicadores por descrição e código oficial do produto", description=DESCRICAO)
def produtos(filtros: Filtro) -> RespostaIndicadores:
    with pof.conectar() as db:
        return servico.indicadores(db, filtros, "produto")


@router.get("/monetariedade", summary="Aquisição monetária, não monetária e outras formas", description=DESCRICAO)
def monetariedade(filtros: Filtro) -> RespostaIndicadores:
    with pof.conectar() as db:
        return servico.indicadores(db, filtros, "monetariedade")


@router.get("/ocorrencia", summary="Ocorrência observada e ponderada por UC", description=DESCRICAO)
def ocorrencia(filtros: Annotated[Agrupamento, Query()]) -> RespostaIndicadores:
    with pof.conectar() as db:
        return servico.indicadores(db, filtros, filtros.dimensao)


@router.get("/geografia", summary="Comparar Grande Região, UF ou situação urbana e rural", description=DESCRICAO)
def geografia(filtros: Annotated[Geografia, Query()]) -> RespostaIndicadores:
    with pof.conectar() as db:
        return servico.indicadores(db, filtros, filtros.dimensao)


@router.get("/perfil-socioeconomico", summary="Faixas de renda e composição amostral das UCs", description=DESCRICAO)
def perfil(filtros: Filtro) -> RespostaPerfil:
    with pof.conectar() as db:
        return servico.perfil(db, filtros)


@router.get("/contexto", summary="Comparar contexto, instrumento ou forma de aquisição", description=DESCRICAO)
def contexto(filtros: Annotated[Contexto, Query()]) -> RespostaIndicadores:
    with pof.conectar() as db:
        return servico.indicadores(db, filtros, filtros.dimensao)


@router.get("/qualidade", summary="Completude, imputação, aplicabilidade e renda",
            description="Contagens nos dois recortes separados sob os mesmos filtros. A renda usa o domínio de UCs.")
def qualidade(filtros: Filtro) -> RespostaQualidade:
    with pof.conectar() as db:
        return servico.qualidade(db, filtros)


@router.get("/precisao", dependencies=SemParametros, summary="Situação da validação estatística")
def precisao() -> Precisao:
    return catalogo.PRECISAO


@router.get("/indicadores", dependencies=SemParametros,
            summary="Catálogo analítico e vínculos com o dicionário original")
def indicadores() -> CatalogoDerivado:
    return catalogo.catalogo()
