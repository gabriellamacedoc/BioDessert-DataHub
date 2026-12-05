import json
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.amazon.rotas import router as amazon
from app.api_documentacao import GRUPOS, organizar_openapi
from app.catalogo.rota import router as catalogo
from app.contratos import Fontes, Preferencias
from app.configuracao import Modo, modo_execucao, origens_cors
from app.consulta.rotas import router as consultas
from app.fcq.rotas import router as fcq
from app.freire.rotas import router as freire
from app.frente_c.rotas import router as frente_c
from app.kowalska.rotas import router as kowalska
from app.parametros import sem_parametros
from app.pof_analitica.rotas import router as pof_analitica
from app.routes import pof
from app.services.evidencias import EvidenciasIndisponiveis, FONTE, ler_evidencias
from app.services.pof import FONTE as FONTE_POF

WEB = Path(__file__).with_name("web")
comum = APIRouter()


def criar_app(modo: Modo | None = None):
    modo = modo_execucao(modo)
    app = FastAPI(
        title="BioDessert-DataHub", version="3.1.0", openapi_tags=GRUPOS,
        description=("Frente C — indicadores da POF 2024–2025 e evidências de Freire. "
                     + ("Modo local com cinco fontes, filtros e registros detalhados." if modo == "local" else
                        "Modo público com tabela nacional fixa e arredondada.")),
    )
    app.state.modo = modo
    app.include_router(comum)
    app.include_router(catalogo)
    app.include_router(pof.router if modo == "local" else pof.publico)
    if modo == "local":
        app.include_router(frente_c)
        app.include_router(consultas)
        app.include_router(freire)
        app.include_router(kowalska)
        app.include_router(fcq)
        app.include_router(amazon)
        app.include_router(pof_analitica)
    if modo == "publico" and (origens := origens_cors()):
        app.add_middleware(CORSMiddleware, allow_origins=origens, allow_methods=["GET"])
    app.mount("/static", StaticFiles(directory=WEB), name="static")
    organizar_openapi(app)
    return app


@comum.get("/", include_in_schema=False)
def plataforma():
    return FileResponse(WEB / "index.html")


@comum.get("/preferencias", dependencies=[Depends(sem_parametros)], tags=["Preferências dos consumidores"], summary="Consultar as dez tabelas agregadas de Freire et al.")
def preferencias() -> Preferencias:
    try:
        tabelas = ler_evidencias()
    except EvidenciasIndisponiveis as erro:
        raise HTTPException(503, "Resultados de Freire indisponíveis.") from erro
    return {"fonte": FONTE, "registros": sum(map(len, tabelas.values())),
            "tabelas": tabelas}


@comum.get("/fontes", dependencies=[Depends(sem_parametros)], tags=["Fontes"], summary="Consultar metodologia e dicionário de dados")
def fontes(request: Request) -> Fontes:
    local = request.app.state.modo == "local"
    return {
        "bases": [
            {"id": "pof", "nome": "POF 2024–2025 — IBGE", "referencia": FONTE_POF,
             "metodo": "Recorte de códigos oficiais, com despesas da caderneta coletiva e da despesa individual.",
             "contribuicao": "Descreve aquisições, despesas e perfil socioeconômico por domínio geográfico.",
             "limite": "A divulgação atual não inclui microdados de ingestão pessoal, quantidade física adquirida ou estabelecimento."},
            {"id": "freire", "nome": "Freire et al. (2026)", "referencia": FONTE,
             "metodo": "Extração dos resultados publicados, com 84 registros agregados e qualitativos distribuídos em dez tabelas.",
             "contribuicao": "Ajuda a formular hipóteses de sabor, ingredientes e atributos para a avaliação de sobremesas.",
             "limite": "Amostra de 177 participantes. Consulte denominadores, unidades e status por resultado."},
        ],
        "avaliacoes": "Análise local de lotes autorizados e desidentificados." if local else "Indisponível no modo público.",
        "variaveis": (pof.metadados()["variaveis"] if local else []) + json.loads((WEB / "dicionario.json").read_text()),
    }


app = criar_app()
