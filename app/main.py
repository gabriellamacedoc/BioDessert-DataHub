import json
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.consulta.rotas import router as consultas
from app.database import get_db
from app.routes.produtos import router as produtos
from app.services.estatisticas import painel_estatistico, selecionar_produtos
from app.services.evidencias import EvidenciasIndisponiveis, FONTE, ler_evidencias

WEB = Path(__file__).with_name("web")
app = FastAPI(title="BioDessert-DataHub", version="2.2.0",
              description="Catálogo e consulta Open Food Facts, pesquisa de preferências e análise de avaliações autorizadas.")
app.include_router(consultas)
app.include_router(produtos)
app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.get("/", include_in_schema=False)
def plataforma():
    return FileResponse(WEB / "index.html")


@app.get("/ingredientes", tags=["Ingredientes e composição"], summary="Frequências e composição do levantamento de referência")
def composicao(db: Session = Depends(get_db)):
    return {"fonte": "Open Food Facts — catálogo de referência v2.1",
            **painel_estatistico(selecionar_produtos(db))}


@app.get("/preferencias", tags=["Preferências dos consumidores"], summary="Consultar as dez tabelas agregadas de Freire et al.")
def preferencias():
    try:
        tabelas = ler_evidencias()
    except EvidenciasIndisponiveis as erro:
        raise HTTPException(503, "Resultados de Freire indisponíveis.") from erro
    return {"fonte": FONTE, "registros": sum(map(len, tabelas.values())),
            "tabelas": tabelas}


@app.get("/fontes", tags=["Fontes"], summary="Consultar metodologia e dicionário de dados")
def fontes():
    return {
        "bases": [
            {"id": "of", "nome": "Open Food Facts", "referencia": "https://world.openfoodfacts.org/",
             "metodo": "Levantamento inicial curado v2.1, com 298 produtos, 85 marcas e 91 campos com ID. A consulta direta é independente.",
             "contribuicao": "Mapeia sabores, ingredientes e composição já observados em produtos.",
             "limite": "Cadastro colaborativo. Frequências do catálogo descrevem a oferta observada."},
            {"id": "freire", "nome": "Freire et al. (2026)", "referencia": FONTE,
             "metodo": "Extração dos resultados publicados, com 84 registros agregados e qualitativos distribuídos em dez tabelas.",
             "contribuicao": "Ajuda a formular hipóteses de sabor, ingredientes e atributos para a avaliação de sobremesas.",
             "limite": "Amostra de 177 participantes. Consulte denominadores, unidades e status por resultado."},
        ],
        "avaliacoes": "Sem conector externo autorizado. Analise somente lotes autorizados e desidentificados.",
        "variaveis": json.loads((WEB / "dicionario.json").read_text(encoding="utf-8")),
    }
