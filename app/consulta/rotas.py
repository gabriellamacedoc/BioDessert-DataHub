from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, StrictBool, ValidationError, field_validator

from app.consulta import avaliacoes, conectores, transporte

router = APIRouter()
Categoria = Literal["iogurtes", "kefir", "leites-fermentados", "sobremesas-lacteas", "pudins", "mousses"]
Limite = Annotated[int, Query(ge=1, le=20, description="Página limitada da fonte, sem coleta em lote.")]
Pagina = Annotated[int, Query(ge=1, le=10)]
CodBarras = Annotated[str, Path(pattern=r"^[0-9]{8,24}$", description="Código textual, preservando zeros iniciais.")]
BRUTO_MAXIMO = 900_000
AVISOS_CATALOGO = ["Rótulo e cadastro externo; campos ausentes e alegações não são evidência de preferência ou validação clínica.",
                  "Nutrientes preservam a convenção do campo de origem. Confirme a base declarada, inclusive massa ou volume, antes de comparar."]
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


def responder(fn, *, consulta, fonte, unidade, limitacoes, esquema=()):
    t = transporte.agora().isoformat()
    valores = dict(consulta=consulta, fonte=fonte, consultado_em=t, origem="externa", unidade=unidade, limitacoes=limitacoes)
    try:
        dados, total = fn()
    except transporte.FalhaFonte as erro:
        return RespostaConsulta(**valores, estado=erro.estado, mensagem=str(erro), aguarde_segundos=erro.espera,
                                campos_ausentes=list(esquema))
    chaves = set(esquema).union(*(d for d in dados))
    disponiveis = {k for k in chaves if any(d.get(k) is not None and d.get(k) not in ("", [], {}) for d in dados)}
    ausentes = {k for k in chaves if not dados or any(d.get(k) is None or d.get(k) in ("", [], {}) for d in dados)}
    refs = list(dict.fromkeys(d["referencia"] for d in dados if d.get("referencia")))
    return RespostaConsulta(**valores, estado="ok" if dados else "vazio", quantidade=len(dados),
                            total_informado_pela_fonte=total, dados=dados, campos_disponiveis=sorted(disponiveis),
                            campos_ausentes=sorted(ausentes), referencias=refs)


def _produtos(categoria, pais, marca, limite, pagina):
    def buscar():
        return conectores.buscar_produtos(categoria, pais, marca, limite, pagina)
    return buscar


@router.get("/produtos/open-food-facts", tags=["Produtos"], response_model=RespostaConsulta,
            summary="Consultar uma página da Open Food Facts",
            description="Exemplo: categoria=iogurtes&pais=brazil&limite=2. Falha externa retorna estado explícito; não consulta o acervo local.")
def produtos(categoria: Categoria = "iogurtes", pais: Annotated[str | None, Query(pattern=r"^[a-z][a-z-]{1,29}$")] = "brazil",
             marca: Annotated[str | None, Query(pattern=r"^[a-z0-9][a-z0-9-]{0,59}$")] = None,
             nome_na_pagina: Annotated[str | None, Query(min_length=2, max_length=100)] = None,
             limite: Limite = 10, pagina: Pagina = 1):
    q = dict(categoria=categoria, pais=pais, marca=marca, limite=limite, pagina=pagina)
    def buscar():
        linhas, total = _produtos(**q)()
        if nome_na_pagina:
            termo = avaliacoes._normalizar(nome_na_pagina)
            linhas = [p for p in linhas if p["nome"] and termo in avaliacoes._normalizar(p["nome"])]
        return linhas, total
    return responder(buscar, consulta={**q, "nome_na_pagina": nome_na_pagina},
                     fonte="off", unidade="produto cadastrado", limitacoes=[*AVISOS_CATALOGO,
                     "Nome é filtro apenas da página recuperada; o total da fonte permanece o da consulta por categoria e tags."],
                     esquema=conectores.normalizar_produto({}))


@router.get("/produtos/open-food-facts/{codigo}", tags=["Produtos"], response_model=RespostaConsulta, summary="Buscar código de barras na Open Food Facts")
def produto(codigo: CodBarras):
    return responder(lambda: conectores.produto(codigo), consulta={"codigo": codigo},
                     fonte="off", unidade="produto cadastrado", limitacoes=AVISOS_CATALOGO, esquema=conectores.normalizar_produto({}))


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
             responses={413: {"description": "Corpo acima do limite"}, 422: {"description": "Entrada inválida sem eco do texto"}})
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
                            fonte="lote_enviado", consultado_em=transporte.agora().isoformat(), estado="ok",
                            origem=lote.natureza, quantidade=len(dados), unidade="aspecto analisado", dados=dados,
                            campos_disponiveis=list(dados[0]), limitacoes=[
                                "Diferença entre avaliações com menção e número de ocorrências. Uma avaliação pode mencionar vários aspectos.",
                                "Palavras e expressões de recompra são sinais lexicais; não inferem polaridade, preferência ou ação futura.",
                                "Amostra enviada, sem avaliação de representatividade; vocabulário restrito e contexto não inferido."
                            ])
