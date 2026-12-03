from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Estado = Literal["conferido", "aproximado", "conflitante", "indisponivel"]
Componente = Literal["questionario", "sensorial", "laboratorio"]
Demografia = Literal["sexo", "idade", "residencia", "ocupacao"]


class Paginacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limite: int = Field(100, ge=1, le=500, description="Quantidade máxima de registros por página.")
    offset: int = Field(0, ge=0, description="Quantidade de registros anteriores à página.")


class FiltrosOrigem(Paginacao):
    estado_validacao: Estado | None = Field(
        None, description="Estado editorial. Resultados conflitantes exigem seleção explícita.")
    tabela: int | None = Field(None, ge=1, le=10, description="Número da tabela no artigo.")
    figura: int | None = Field(None, ge=1, le=4, description="Número da figura no artigo.")


class FiltrosResultados(FiltrosOrigem):
    variavel: str | None = Field(None, min_length=1, max_length=120, description="ID ou rótulo da variável.")
    categoria: str | None = Field(None, min_length=1, max_length=200, description="ID ou rótulo da opção.")
    componente: Componente | None = None
    sexo: str | None = Field(None, min_length=1, max_length=100)
    faixa_etaria: str | None = Field(None, min_length=1, max_length=100)
    residencia: str | None = Field(None, min_length=1, max_length=100)
    ocupacao: str | None = Field(None, min_length=1, max_length=100)
    ordem: Literal["original", "frequencia_desc", "percentual_desc"] = Field(
        "original", description="Ordem original ou por frequência publicada. Percentuais de bases diferentes são ordenados em blocos.")


class FiltrosTestes(FiltrosOrigem):
    variavel: str | None = Field(None, min_length=1, max_length=120)
    estratificacao: Demografia | None = Field(None, description="Variável demográfica do teste inteiro.")
    ordem: Literal["original", "coeficiente_desc"] = "original"


class FiltrosDicionario(Paginacao):
    limite: int = Field(200, ge=1, le=500)
    tabela: str | None = Field(None, min_length=1, max_length=80, description="Nome técnico da relação.")
    ordem: Literal["original", "campo"] = "original"


class FiltrosAuditoria(Paginacao):
    estado_validacao: Estado | None = None
    componente: Componente | None = None
    ordem: Literal["original", "pagina"] = "original"


class Origem(BaseModel):
    id: str
    fonte_id: str
    pagina_impressa: int
    pagina_pdf: int
    tipo: str
    tabela: int | None
    figura: int | None
    painel: str | None
    linha: str | None
    coluna: str | None


class Categoria(BaseModel):
    id: str
    variavel_id: str
    nome_pt: str
    nome_original: str
    ordem: int


class VariavelAnalitica(BaseModel):
    id: str
    componente_id: Componente
    nome_pt: str
    nome_original: str
    tipo_resposta: str
    unidade: str
    max_selecoes: int | None
    pagina_impressa: int
    estado: Estado
    limitacoes: str | None


class BaseAgregacao(BaseModel):
    id: str
    variavel_id: str | None
    componente_id: Componente
    n: int | None
    n_marcacoes: int | None
    tipo_denominador: str
    filtro: str | None
    estado: Estado
    origem: Origem
    estratos: list[Categoria]


class Observacao(BaseModel):
    id: str
    tema: str
    detalhe: str
    estado: Estado
    resultado_id: str | None
    teste_id: str | None
    origem: Origem


class Resultado(BaseModel):
    id: str
    variavel: VariavelAnalitica | None
    categoria: Categoria | None
    base: BaseAgregacao
    origem: Origem
    contagem: int | None
    pct_participantes: float | None
    pct_marcacoes: float | None
    pct_base_nao_explicitada: float | None
    media: float | None
    desvio_padrao: float | None
    peso: float | None
    valor: float | None
    valor_recalculado: float | None
    literal: str
    estado: Estado
    ressalvas: list[Observacao]


class TesteAssociacao(BaseModel):
    id: str
    variavel: VariavelAnalitica
    estratificacao: VariavelAnalitica
    origem: Origem
    n: int | None
    tipo_coeficiente: str
    coeficiente: float
    chi2: float | None
    gl: int
    p: float | None
    p_mc: float | None
    p_limite: float | None
    p_mc_limite: float | None
    literal: str
    estado: Estado
    ressalvas: list[Observacao]


class Pagina[T](BaseModel):
    fonte: Literal["kowalska"] = "kowalska"
    total: int
    limite: int
    offset: int
    dados: list[T]


class ListaResultados(Pagina[Resultado]):
    limitacoes: list[str]
    conceitos: dict[str, str] = Field(default_factory=dict)


class CampoDicionario(BaseModel):
    tabela: str
    campo: str
    nome_pt: str
    nome_original: str
    descricao: str
    tipo_dado: str
    unidade_medida: str
    valores_permitidos: str
    denominador: str
    fonte: str
    localizacao_artigo: str
    estado_validacao: str
    limitacoes: str
    natureza: Literal["campo_tecnico", "medida", "metadado"]


class Dicionario(Pagina[CampoDicionario]):
    variaveis_analiticas: list[VariavelAnalitica]
    categorias: list[Categoria]


class ComponenteEstudo(BaseModel):
    id: Componente
    fonte_id: str
    nome_pt: str
    nome_original: str
    n: int
    unidade: str
    periodo: str | None
    descricao: str


class FonteEstudo(BaseModel):
    id: str
    referencia: str
    licenca: str
    url_licenca: str
    licenca_pagina: int
    adaptacoes: str
    deposito_doi: str
    deposito_licenca: str


class InventarioTabela(BaseModel):
    tabela: str
    campos: int
    registros: int


class ResumoPesquisa(BaseModel):
    fonte: FonteEstudo
    componentes: list[ComponenteEstudo]
    limitacoes: list[str]
    inventario: list[InventarioTabela]
    resultados_agregados: int
    registros_auxiliares: int
    variaveis_analiticas: int
    campos_documentados: int
    indicadores: list[Resultado]


class Auxiliar(BaseModel):
    id: str
    base: BaseAgregacao
    origem: Origem
    tipo: str
    n: int | None
    total_marcacoes: int | None
    pct_marcacoes: float | None
    pct_participantes: float | None
    literal: str
    estado: Estado


class ReferenciaExterna(BaseModel):
    id: str
    referencia: str
    contexto: str
    origem: Origem


class Metodologia(BaseModel):
    fonte: FonteEstudo
    componentes: list[ComponenteEstudo]
    limitacoes: list[str]
    analise_estatistica: str
    registros_auxiliares: list[Auxiliar]
    referencias_externas: list[ReferenciaExterna]
