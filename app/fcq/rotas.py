from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.fcq import repositorio, servico
from app.fcq.modelos import (
    FiltrosAuditoria, FiltrosCruzamentos, FiltrosDicionario, FiltrosDimensoes, FiltrosEscores,
    FiltrosEstatisticas, FiltrosItem, FiltrosPerfil, FiltrosRanking, FiltrosRespostas, Pagina,
)
from app.parametros import sem_parametros, sem_repetidos

router = APIRouter(prefix="/fcq", responses={503: {"description": "Acervo local FCQ indisponível"}})

SIMPLES = {
    "resumo": (servico.resumo, "Visão geral do FCQ Brazil"),
    "metodologia": (servico.metodologia, "Coleta, escala, licença e incompatibilidade das planilhas"),
    "questionario": (servico.questionario, "Estrutura do instrumento e cobertura do mapeamento"),
    "qualidade-dados": (servico.qualidade, "Completude e validade por planilha"),
}
LISTAS = {
    "perfil-socioeconomico": (servico.perfil, FiltrosPerfil, "Frequências do perfil bruto por categoria"),
    "dimensoes": (servico.dimensoes, FiltrosDimensoes, "Estruturas original e depositada"),
    "itens": (servico.itens, FiltrosItem, "Enunciados bilíngues e correspondência aproximada"),
    "distribuicao-respostas": (servico.distribuicao, FiltrosRespostas, "Distribuição de 1 a 7 entre respostas válidas"),
    "estatisticas-descritivas": (servico.estatisticas, FiltrosEstatisticas, "Estatísticas por escopo e medida"),
    "escores-depositados": (servico.escores, FiltrosEscores, "Distribuição marginal dos oito escores depositados"),
    "ranking-dimensoes": (servico.ranking, FiltrosRanking, "Importância descritiva pelas médias marginais"),
    "cruzamentos": (servico.cruzamentos, FiltrosCruzamentos, "Cruzamentos exploratórios entre perfil e itens brutos"),
    "dicionario": (servico.dicionario, FiltrosDicionario, "Campos de tabelas e visões, variáveis lógicas e códigos"),
    "auditoria": (servico.auditoria, FiltrosAuditoria, "Divergências e registros de auditoria agregados"),
}
DESCRICOES = {
    "perfil-socioeconomico": servico.PROTECAO,
    "cruzamentos": servico.PROTECAO + " A visão local contém 972 cruzamentos antes da proteção de grupos.",
    "escores-depositados": servico.LIMITACOES[2],
    "ranking-dimensoes": servico.LIMITACOES[2],
    "estatisticas-descritivas": "DP amostral usa n_validos − 1; invalidez e ausência não entram no cálculo.",
}


def registrar_simples(rota, consultar, titulo):
    @router.get(f"/{rota}", name=f"fcq_{rota.replace('-', '_')}", summary=titulo,
                dependencies=[Depends(sem_parametros)])
    def endpoint() -> dict:
        with repositorio.conectar() as db:
            return consultar(db)


def registrar_lista(rota, consultar, filtros_modelo, titulo):
    @router.get(f"/{rota}", name=f"fcq_{rota.replace('-', '_')}", summary=titulo,
                description=DESCRICOES.get(rota), dependencies=[Depends(sem_repetidos)],
                response_model=dict if rota == "dicionario" else Pagina)
    def endpoint(filtros: Annotated[filtros_modelo, Query()]):
        with repositorio.conectar() as db:
            return consultar(db, filtros)


for caminho, configuracao in SIMPLES.items():
    registrar_simples(caminho, *configuracao)
for caminho, configuracao in LISTAS.items():
    registrar_lista(caminho, *configuracao)


def exemplos():
    from fastapi import HTTPException

    respostas = {}
    try:
        with repositorio.conectar() as db:
            for rota, (consultar, _) in SIMPLES.items():
                respostas[f"/fcq/{rota}"] = consultar(db)
            for rota, (consultar, modelo, _) in LISTAS.items():
                exemplo = consultar(db, modelo(limite=1))
                respostas[f"/fcq/{rota}"] = exemplo.model_dump(mode="json") if isinstance(exemplo, Pagina) else exemplo
    except HTTPException as erro:
        if erro.status_code != 503:
            raise
    return respostas
