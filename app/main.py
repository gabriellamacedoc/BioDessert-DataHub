from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal, engine, get_db
from app.models.produto import Produto
from app.routes import produtos, analises, evidencias

from app.services.evidencias import DOI, FONTE
from app.services.estatisticas import listar_versoes_dados


@asynccontextmanager
async def lifespan(_):
    try:
        with SessionLocal() as db:
            db.execute(select(Produto).limit(0))
        yield
    finally:
        engine.dispose()

app = FastAPI(
    title="BioDessert DataHub",
    description="""
    API de pesquisa da Frente C - Consumidores.

    Disponibiliza informações sobre produtos lácteos,
    ingredientes, composição nutricional e características
    de produtos cadastrados na Open Food Facts.

    Fonte: Open Food Facts.
    Licença da base: Open Database License (ODbL).
    """,
    version="2.2.0",
    lifespan=lifespan
)

app.include_router(produtos.router)
app.include_router(analises.router)
app.include_router(evidencias.router)
app.mount(
    "/dashboard",
    StaticFiles(directory=Path(__file__).with_name("dashboard"), html=True),
    name="dashboard",
)


@app.get("/", tags=["Geral"])
def inicio(db: Session = Depends(get_db)):
    versoes = listar_versoes_dados(db)
    return {
        "projeto": "BioDessert DataHub",
        "frente": "Frente C - Consumidores",
        "versao": app.version,
        "versao_dados": versoes[0] if len(versoes) == 1 else None,
        "versoes_dados": versoes,
        "status": "API em funcionamento",
        "documentacao": "/docs",
        "dashboard": "/dashboard/"
    }


@app.get("/fontes", tags=["Geral"])
def fontes():

    return [
        {
            "nome": "Open Food Facts",
            "tipo": "Base de produtos alimenticios",
            "url": "https://world.openfoodfacts.org/",
            "licenca": "ODbL",
            "situacao": "Integrada"
        },
        {
            "nome": "Consumer Behavior and Choice for New Dairy Product",
            "tipo": "Pesquisa de consumidores",
            "doi": "10.58116/UEK/PUBLZH",
            "situacao": "Fonte catalogada"
        },
        {
            "nome": "Freire et al. (2026)",
            "tipo": "Evidências científicas agregadas",
            "doi": DOI,
            "url": FONTE,
            "situacao": "Resultados agregados conferidos no PDF",
            "disponibilidade_dados": "Mediante solicitação aos autores (p. 11).",
            "microdados_integrados": False,
        },
        {
            "nome": "Consumer Behavior and Choice for New Dairy Product",
            "tipo": "Pesquisa de consumidores",
            "doi": "10.58116/UEK/PUBLZH",
            "situacao": "Fonte catalogada"
        },
    ]
