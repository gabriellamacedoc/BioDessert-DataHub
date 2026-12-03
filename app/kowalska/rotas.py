from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.kowalska import servico
from app.kowalska.modelos import (
    Dicionario, FiltrosAuditoria, FiltrosDicionario, FiltrosResultados, FiltrosTestes,
    ListaResultados, Metodologia, Observacao, Pagina, ResumoPesquisa, TesteAssociacao,
)
from app.parametros import sem_parametros, sem_repetidos

router = APIRouter(
    prefix="/kowalska", responses={503: {"description": "Acervo local indisponível ou incompatível"}},
)
Acervo = Annotated[servico.Acervo, Depends(servico.carregar)]
SEM_PARAMETROS = [Depends(sem_parametros)]
SEM_REPETIDOS = [Depends(sem_repetidos)]

RESULTADOS = {
    "perfil-demografico": ("Composição demográfica da amostra", servico.PERFIL, None),
    "frequencia-consumo": ("Frequência declarada de consumo de leite e lácteos", {"frequencia"}, None),
    "barreiras": ("Motivos de consumo infrequente ou nulo", {"motivo"}, None),
    "criterios-escolha": ("Critérios de escolha de lácteos", {"criterio"}, None),
    "motivacoes": ("Motivações declaradas para escolha de lácteos", {"motivacao"}, None),
    "tipos-iogurte": ("Tipos de iogurte escolhidos", {"tipo"}, None),
    "preferencias-textura": ("Textura preferida de iogurte", {"textura"}, None),
    "formas-consumo": ("Como os participantes consomem iogurte", {"forma"}, None),
    "fontes-informacao": ("Fontes de informação sobre novos iogurtes", {"informacao"}, None),
    "qualidade-percebida": ("Características de qualidade percebida", {"qualidade"}, None),
    "interesse-inovacao": ("Interesse declarado em iogurte inovador", {"interesse"}, None),
    "ingredientes-desejados": ("Ingredientes sugeridos para inovação", {"ingrediente"}, None),
    "avaliacao-sensorial": ("Notas do painel treinado e pesos dos atributos", None, "sensorial"),
    "ensaios-fisico-quimicos": ("Medições físico-químicas por produto", None, "laboratorio"),
}


@router.get("/resumo", dependencies=SEM_PARAMETROS, summary="Visão geral da pesquisa de Kowalska et al.")
def resumo(acervo: Acervo) -> ResumoPesquisa:
    return servico.resumo(acervo)


@router.get("/metodologia", dependencies=SEM_PARAMETROS,
            summary="Amostra, método, denominadores auxiliares e bibliografia")
def metodologia(acervo: Acervo) -> Metodologia:
    return servico.metodologia(acervo)


def registrar_resultados(rota, titulo, variaveis, componente):
    recortes = [nome for nome, dim in servico.DEMOGRAFIA.items()
                if variaveis == servico.PERFIL or dim in {servico.CRUZAMENTOS.get(v) for v in variaveis or ()}]
    descricao = (
        "Agregados publicados, com bases e procedência próprias. "
        "Use estado_validacao=conflitante para ver conflitos e ressalvas. "
        + ("Filtro demográfico publicado: " + ", ".join(recortes) + ". Use uma dimensão por vez."
           if recortes else "A consulta não tem filtro demográfico publicado.")
    )

    @router.get(f"/{rota}", name=f"kowalska_{rota.replace('-', '_')}", dependencies=SEM_REPETIDOS,
                summary=titulo, description=descricao)
    def consultar(acervo: Acervo, filtros: Annotated[FiltrosResultados, Query()]) -> ListaResultados:
        return servico.listar_resultados(acervo, filtros, variaveis, componente)


for rota, (titulo, variaveis, componente) in RESULTADOS.items():
    registrar_resultados(rota, titulo, variaveis, componente)


@router.get("/testes-associacao", dependencies=SEM_REPETIDOS, summary="Associações bivariadas publicadas")
def testes(acervo: Acervo, filtros: Annotated[FiltrosTestes, Query()]) -> Pagina[TesteAssociacao]:
    return servico.listar_testes(acervo, filtros)


@router.get("/dicionario", dependencies=SEM_REPETIDOS,
            summary="Campos do SQLite e variáveis analíticas de Kowalska")
def dicionario(acervo: Acervo, filtros: Annotated[FiltrosDicionario, Query()]) -> Dicionario:
    return servico.dicionario(acervo, filtros)


@router.get("/auditoria", dependencies=SEM_REPETIDOS, summary="Ressalvas e observações de auditoria")
def auditoria(acervo: Acervo, filtros: Annotated[FiltrosAuditoria, Query()]) -> Pagina[Observacao]:
    return servico.listar_auditoria(acervo, filtros)
