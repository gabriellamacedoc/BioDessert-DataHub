import json
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from app import contratos
from app.parametros import sem_parametros, sem_repetidos
from app.services import pof, pof_publica

router = APIRouter(prefix="/pof", tags=["POF 2024–2025"], dependencies=[Depends(sem_repetidos)])
publico = APIRouter(prefix="/pof", tags=["POF 2024–2025"], dependencies=[Depends(sem_parametros)])
SemParametros = [Depends(sem_parametros)]


class Filtros(BaseModel):
    model_config = ConfigDict(extra="forbid")
    categoria: pof.Categoria | None = None
    uf: Literal["11", "12", "13", "14", "15", "16", "17", "21", "22", "23", "24", "25",
                "26", "27", "28", "29", "31", "32", "33", "35", "41", "42", "43", "50",
                "51", "52", "53"] | None = None
    regiao: Literal["Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"] | None = None
    situacao: Literal["1", "2"] | None = None
    faixa: Literal["ate_2000", "2000_4000", "4000_8000", "8000_16000", "mais_16000", "ausente"] | None = None
    forma: int | None = Field(None, ge=1, le=12)
    modulo: Literal["CADERNETA_COLETIVA", "DESPESA_INDIVIDUAL"] | None = None


class Paginacao(Filtros):
    limite: int = Field(25, ge=1, le=100)
    offset: int = Field(0, ge=0, le=2**63-1)


Filtro = Annotated[Filtros, Query()]
Pagina = Annotated[Paginacao, Query()]
Dimensao = Literal["categorias", "despesas", "geografia", "comparacoes-regionais",
                   "faixas-renda", "formas-aquisicao", "situacao-domiciliar", "indicadores"]


def metadados():
    def ler(caminho, padrao):
        try:
            return json.loads(caminho.read_text())
        except FileNotFoundError:
            return padrao
        except (OSError, ValueError) as erro:
            raise HTTPException(503, "Metadados da POF indisponíveis.") from erro

    return {"modo": "local", "fonte": pof.FONTE, "edicao": "2024–2025", "revisao": "2026-11-30",
            "metodologia": pof.METODO,
            "originais": ler(pof.POF / "manifesto.json", []),
            "validacao": ler(pof.POF / "tratados/validacao.json", {}),
            "variaveis": ler(pof.POF / "tratados/dicionario.json", [])}


@router.get("/metadados", dependencies=SemParametros, summary="Proveniência, metodologia e dicionário da POF")
def fonte() -> contratos.MetadadosLocais:
    return metadados()


@router.get("/opcoes", dependencies=SemParametros, summary="Categorias e valores dos filtros")
def opcoes() -> contratos.Opcoes:
    with pof.conectar() as db:
        return pof.opcoes(db)


def consultar_pagina(filtros: Paginacao, incertas: bool):
    with pof.conectar() as db:
        return pof.aquisicoes(db, filtros.model_dump(exclude={"limite", "offset"}),
                             filtros.limite, filtros.offset, incertas)


@router.get("/aquisicoes", summary="Aquisições e despesas do recorte conservador")
def aquisicoes(filtros: Pagina) -> contratos.PaginaAquisicoes:
    return consultar_pagina(filtros, False)


@router.get("/classificacao-incerta", summary="Pudins e sobremesas genéricas em revisão")
def classificacao_incerta(filtros: Pagina) -> contratos.PaginaAquisicoes:
    return consultar_pagina(filtros, True)


@router.get("/perfil", summary="Perfil amostral das UCs com registros no filtro")
def perfil(filtros: Filtro) -> contratos.RespostaPerfil:
    with pof.conectar() as db:
        return {"metodologia": pof.METODO, "dados": pof.perfil(db, filtros.model_dump())}


@router.get("/painel", summary="Indicadores e dimensões para o dashboard")
def painel(filtros: Filtro) -> contratos.RespostaPainel:
    valores = filtros.model_dump()
    with pof.conectar() as db:
        dados = {dim: pof.agrupar(db, valores, dim) for dim in pof.DIMENSOES if dim != "despesas"}
        dados["perfil"] = pof.perfil(db, valores)
    return {"metodologia": pof.METODO, "dados": dados}


@router.get("/{indicador}", summary="Agrupar aquisições e despesas por dimensão")
def estatistica(indicador: Dimensao, filtros: Filtro) -> contratos.RespostaIndicadores:
    with pof.conectar() as db:
        return {"metodologia": pof.METODO, "dados": pof.agrupar(db, filtros.model_dump(), indicador)}


@publico.get("/metadados", summary="Fonte, metodologia e regras da divulgação agregada")
def metadados_publicos() -> contratos.MetadadosPublicos:
    return {"modo": "publico", "fonte": pof.FONTE, "edicao": "2024–2025",
            "revisao": "2026-11-30", "metodologia": pof.METODO,
            "publicacao": pof_publica.PUBLICACAO}


@publico.get("/publico", summary="Tabela nacional fixa de indicadores aproximados por categoria")
def publicacao() -> contratos.Publicacao:
    return {**pof_publica.ler(), "metodologia": pof_publica.PUBLICACAO}
