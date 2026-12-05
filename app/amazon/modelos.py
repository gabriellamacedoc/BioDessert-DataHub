from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Texto = Annotated[str, Field(min_length=1, max_length=100)]
Asin = Annotated[str, Field(pattern=r"^[0-9A-Z]{10}$")]
Coorte = Literal["etapa2", "nova_com_rotulo_iogurte", "nova_sem_rotulo_iogurte"]
Estado = Literal["direto", "adjacente", "ambigua", "excluido", "pendente_automatica"]
Revisao = Literal["revisada", "nao_revisada"]
Polaridade = Literal["positiva", "negativa", "neutra", "mista", "indeterminada"]


class Paginacao(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limite: int = Field(25, ge=1, le=100, description="Máximo de linhas por página.")
    offset: int = Field(0, ge=0, description="Quantidade de linhas anteriores à página.")


class FiltrosProduto(Paginacao):
    categoria: Texto | None = Field(None, description="Rótulo de tipo no catálogo consolidado.")
    estado: Estado | None = Field(None, description="Estado da curadoria de famílias.")
    parent_asin: Asin | None = None
    agrupar: Literal["familia", "categoria"] = "familia"


class FiltrosComerciais(Paginacao):
    categoria: Texto | None = None
    estado: Estado | None = None
    parent_asin: Asin | None = None
    tipo: Literal["caracteristica", "composicao", "alegacao", "restricao"] | None = None
    grupo: Texto | None = None
    natureza: Literal["projecao_original", "extracao_literal"] | None = None


class FiltrosAvaliacao(Paginacao):
    categoria: Texto | None = Field(None, description="Categoria primária da família de anúncios.")
    coorte: Coorte | None = None
    revisao: Revisao | None = Field(None, description="Existência de revisão individual da avaliação.")
    parent_asin: Asin | None = None
    asin: Asin | None = None


class FiltrosNotas(FiltrosAvaliacao):
    agrupar: Literal["nota", "familia", "variante", "ano"] = "nota"
    nota: int | None = Field(None, ge=1, le=5)


class FiltrosPercepcao(FiltrosAvaliacao):
    atributo: Texto | None = None
    polaridade: Polaridade | None = None
    universo: Literal["produto_provavel", "todas_atribuicoes"] = "produto_provavel"


class FiltrosExperiencia(FiltrosAvaliacao):
    tipo: Texto | None = Field(None, description="Tipo de item, como problemas_identificados ou sugestao_melhoria.")


class FiltrosQualidade(Paginacao):
    secao: Literal["metricas", "cobertura", "auditoria_polaridade"] = "metricas"
    tema: Texto | None = None


class FiltrosDicionario(Paginacao):
    relacao: Texto | None = None
    objeto: Literal["table", "view"] | None = None


class Pagina[T](BaseModel):
    total: int
    limite: int
    offset: int
    dados: list[T]
    denominador: str


class Resumo(BaseModel):
    fonte: str
    indicadores: dict[str, int]
    inventario: dict[str, int]
    opcoes: dict[str, list[str]]


class Metodologia(BaseModel):
    referencia: str
    periodo_inicio: str
    periodo_fim: str
    limitacoes: list[str]
    versoes: list[dict[str, str | int | None]]


class Produto(BaseModel):
    parent_asin: str
    titulo: str
    loja: str | None
    estado: str
    base: str | None
    alegacao: str | None
    confianca: str
    categoria: str | None


class CategoriaProduto(BaseModel):
    categoria: str
    estado: str
    familias_n: int
    denominador_n: int


class Fato(BaseModel):
    parent_asin: str
    grupo: str
    tipo: str
    natureza: str
    campo_origem: str
    valor_json: str | None
    trecho: str | None
    estado: str


class Contagem(BaseModel):
    grupo: str
    avaliacoes_n: int
    elegiveis_n: int
    duplicadas_n: int
    denominador_n: int


class Percepcao(BaseModel):
    categoria: str
    atributo: str
    polaridade: str
    avaliacoes_n: int
    denominador_n: int


class Experiencia(BaseModel):
    tipo: str
    categoria: str
    avaliacoes_n: int
    denominador_n: int


class Beneficio(BaseModel):
    categoria: str
    tipo_relato: str
    validade_clinica: str
    avaliacoes_n: int
    denominador_n: int


class Campo(BaseModel):
    relacao: str
    objeto: Literal["table", "view"]
    variavel: str
    tipo_sql: str
    descricao: str
    unidade: str
    origem: str
    metodo_extracao: str
    valores_permitidos: str
    permite_ausencia: str
    total: int
    preenchidos: int
    cobertura_pct: float | None
    limitacoes: str
    estado_validacao: str



class MetricaTema(BaseModel):
    metodo: str
    versao_teste: str
    tema: str
    arquivo: str
    avaliacoes_n: int | None
    decisoes_n: int | None
    positivos_referencia: int | None
    positivos_previstos: int | None
    vp: int
    fp: int
    fn: int
    vn: int
    precisao_pct: float | None
    revocacao_pct: float | None
    f1_pct: float | None


class Cobertura(BaseModel):
    arquivo: str
    versao: str
    linha: int
    indicador: str | None
    dados_json: str


class AuditoriaPolaridade(BaseModel):
    atributo: str
    resultado: str
    avaliacoes_n: int
    denominador_n: int


class PaginaMetricas(Pagina[MetricaTema]):
    secao: Literal["metricas"]


class PaginaCobertura(Pagina[Cobertura]):
    secao: Literal["cobertura"]


class PaginaAuditoriaPolaridade(Pagina[AuditoriaPolaridade]):
    secao: Literal["auditoria_polaridade"]


RespostaQualidade = Annotated[
    PaginaMetricas | PaginaCobertura | PaginaAuditoriaPolaridade,
    Field(discriminator="secao"),
]
