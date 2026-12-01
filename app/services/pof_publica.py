import logging
import os
from pathlib import Path
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.services import pof

logger = logging.getLogger(__name__)
PUBLICACAO = {
    "abrangencia": "Brasil, recorte conservador, todas as formas de aquisição.",
    "protecao": "Tabela nacional fixa, sem cruzamentos, totais suplementares ou acesso às linhas. Cada categoria exige pelo menos 100 domicílios e contribuição máxima de 10% por domicílio nas duas medidas antes do arredondamento.",
    "arredondamento": "Registros amostrais em múltiplos de 10 e despesa mensal média ponderada por UC em múltiplos de R$ 0,10.",
}


class CategoriaPublica(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    categoria: pof.CategoriaConservadora
    registros_amostrais_aproximados: int = Field(ge=100, multiple_of=10)
    despesa_media_mensal_por_uc_rs_aproximada: float = Field(ge=0, multiple_of=0.1, allow_inf_nan=False)


class TabelaPublica(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revisao: Literal["2026-11-30"]
    categorias: Annotated[list[CategoriaPublica], Field(max_length=6)]

    @field_validator("categorias")
    @classmethod
    def categorias_unicas(cls, linhas):
        if len(linhas) != len({linha.categoria for linha in linhas}):
            raise ValueError("Categorias repetidas na publicação.")
        return linhas


def ler():
    caminho = Path(os.getenv("BIODESSERT_POF_PUBLICA_PATH") or pof.ROOT / "recursos/pof/publicacao.json")
    try:
        return TabelaPublica.model_validate_json(caminho.read_bytes()).model_dump()
    except (OSError, ValidationError) as erro:
        logger.warning("Tabela pública da POF indisponível (%s).", type(erro).__name__)
        raise HTTPException(503, "Tabela pública da POF indisponível.") from erro
