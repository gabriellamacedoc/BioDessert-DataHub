from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, StrictBool, ValidationError, field_validator

from app.consulta import avaliacoes
from app.parametros import sem_parametros

router = APIRouter(dependencies=[Depends(sem_parametros)])
BRUTO_MAXIMO = 900_000


class RespostaConsulta(BaseModel):
    consulta: dict
    fonte: str
    consultado_em: str
    estado: str
    origem: str
    cache: bool = False
    quantidade: int = 0
    total_informado_pela_fonte: int | None = None
    unidade: str
    dados: list[dict] = Field(default_factory=list)
    campos_disponiveis: list[str] = Field(default_factory=list)
    campos_ausentes: list[str] = Field(default_factory=list)
    referencias: list[str] = Field(default_factory=list)
    limitacoes: list[str] = Field(default_factory=list)
    mensagem: str | None = None
    aguarde_segundos: int | None = None


class LoteAvaliacoes(BaseModel):
    model_config = ConfigDict(extra="forbid")
    autorizacao: StrictBool
    @field_validator("autorizacao")
    @classmethod
    def autorizada(cls, valor):
        if not valor:
            raise ValueError("A autorização é obrigatória.")
        return valor

    natureza: Literal["autorizado", "sintetico"]
    textos: Annotated[list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]], Field(min_length=1, max_length=100)]


@router.post("/avaliacoes", tags=["Avaliações"], response_model=RespostaConsulta, summary="Analisar lote autorizado em memória",
             description="Envie somente texto desidentificado e autorizado. A resposta traz contagens, sem ecoar os textos. natureza=sintetico identifica material de teste.",
             openapi_extra={"requestBody": {"required": True, "content": {"application/json": {
                 "schema": LoteAvaliacoes.model_json_schema(),
                 "example": {"autorizacao": True, "natureza": "sintetico", "textos": ["Exemplo fictício: textura cremosa e preço alto."]}
             }}}},
             responses={413: {"description": "Corpo acima do limite"}, 415: {"description": "Content-Type diferente de application/json"},
                        422: {"description": "Entrada inválida sem eco do texto"}})
async def analisar_avaliacoes(request: Request):
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
        raise HTTPException(415, "Use Content-Type application/json.")
    corpo = bytearray()
    async for parte in request.stream():
        if len(corpo) + len(parte) > BRUTO_MAXIMO:
            raise HTTPException(413, "Lote acima do limite.")
        corpo.extend(parte)
    try:
        lote = LoteAvaliacoes.model_validate_json(corpo)
    except ValidationError as erro:
        raise HTTPException(422, "Envie de 1 a 100 textos não vazios, natureza e confirmação explícita de autorização.") from erro
    dados = avaliacoes.analisar(lote.textos)
    return RespostaConsulta(consulta={"quantidade_avaliacoes": len(lote.textos), "metodo": "lexical-pt-en-v1"},
                            fonte="lote_enviado", consultado_em=datetime.now(timezone.utc).isoformat(), estado="ok",
                            origem=lote.natureza, quantidade=len(dados), unidade="aspecto analisado", dados=dados,
                            campos_disponiveis=list(dados[0]), limitacoes=[
                                "Diferença entre avaliações com menção e número de ocorrências. Uma avaliação pode mencionar vários aspectos.",
                                "Palavras e expressões de recompra são sinais lexicais; não inferem polaridade, preferência ou ação futura.",
                                "Amostra enviada, sem avaliação de representatividade; vocabulário restrito e contexto não inferido."
                            ])
