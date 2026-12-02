from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Dimensao(StrEnum):
    ESTUDO = "estudo"
    PERFIL = "perfil_dos_participantes"
    SABORES = "preferencias_de_sabores"
    INGREDIENTES = "ingredientes_funcionais"
    MOTIVACOES = "motivacoes_de_consumo"
    BARREIRAS = "barreiras_de_consumo"
    HABITOS = "habitos_declarados"
    SENSORIAIS = "caracteristicas_sensoriais"
    PERCEPCOES = "necessidades_e_percepcoes"
    CLASSES = "classes_tematicas"
    QUALITATIVAS = "evidencias_qualitativas"
    LIMITACOES = "limitacoes_cientificas"


class Estado(StrEnum):
    CONFERIDO = "Conferido no PDF"
    APROXIMADO = "Aproximado"
    CONFLITANTE = "Conflitante"
    INDISPONIVEL = "Indisponível"


class TipoMedida(StrEnum):
    PARTICIPANTES = "contagem_de_participantes"
    MENCOES = "contagem_de_mencoes"
    SELECOES = "contagem_de_selecoes"
    CORPUS = "percentual_do_corpus_textual"
    QUALITATIVA = "evidencia_qualitativa"
    METODOLOGICA = "metadado_metodologico"


class FiltrosMedida(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo_medida: TipoMedida | None = None
    estado_validacao: Estado | None = None


class FiltrosEvidencias(FiltrosMedida):
    dimensao: Dimensao | None = None


class FiltrosSabores(FiltrosMedida):
    ordem: Literal["fonte", "frequencia_desc", "frequencia_asc"] = "fonte"


class VinculoCatalogo(BaseModel):
    base: Literal["freire"] = "freire"
    tabela: str
    campos: list[str] = Field(description="Nomes técnicos das colunas originais usadas pela ficha.")
    consulta: str = Field(description="Rota do catálogo original filtrada pela tabela.")


class Referencia(BaseModel):
    tabela: str
    id_registro: int
    doi: str
    pagina: int | None
    referencia_artigo: str
    metodo_extracao: str | None
    suporte: Literal["texto", "figura", "texto_aproximado", "sintese_editorial", "ficha_do_estudo"]


class ConteudoClasse(BaseModel):
    termos_associados: str
    necessidades: str
    preferencias: str
    motivacoes: str
    implicacoes_produto: str


class Evidencia(BaseModel):
    id: str
    dimensao: Dimensao
    dimensoes_relacionadas: list[Dimensao]
    categoria: str | None
    variavel: str
    resultado: str
    valor_exato: int | None = Field(description="Contagem transcrita, inclusive quando a versão é conflitante.")
    valor_aproximado: int | None = Field(description="Aproximação do texto ou da leitura visual, quando disponível.")
    unidade_original: str | None = Field(description="Unidade preservada da extração, como participantes ou menções.")
    tipo_medida: TipoMedida = Field(description="Natureza analítica da medida ou tarefa na pesquisa.")
    denominador: int | None = Field(description="Base explícita da contagem, sem inferência a partir de totais.")
    origem_denominador: str | None = Field(description="Referência que sustenta o denominador quando registrado.")
    percentual_publicado: float | None
    margem_editorial: int | None = Field(description="Margem de leitura visual na unidade da contagem. Sem sentido inferencial.")
    estado_validacao: Estado
    origem: Referencia
    interpretacao_cientifica: str
    aplicacao_frente_c: str
    limitacoes: list[str]
    versao_conflito: str | None
    classe: ConteudoClasse | None
    catalogo: VinculoCatalogo
    evidencias_relacionadas: list[str]


class GrupoEvidencias(BaseModel):
    categoria: str
    versao_conflito: str | None
    evidencias: list[str] = Field(description="IDs que apontam para as fichas, sem duplicar o resultado.")


class Destaque(BaseModel):
    evidencia_id: str
    fundamento: str


class ListaEvidencias(BaseModel):
    total: int
    evidencias: list[Evidencia]
    grupos: list[GrupoEvidencias]
    destaques: list[Destaque]


class ResumoPesquisa(BaseModel):
    estudo: Evidencia
    amostra_analitica: int
    respostas_iniciais: int
    excluidas: int
    perguntas: int
    periodo: str
    metodologia: str
    tabelas_originais: int
    registros_originais: int
    por_estado: dict[Estado, int]
    por_dimensao_primaria: dict[Dimensao, int]
    limitacoes: list[str]


class VersaoConflito(BaseModel):
    id: str
    origem: str
    evidencias: list[str]


class Conflito(BaseModel):
    variavel: str
    versoes: list[VersaoConflito]
    limitacao: str


class Qualidade(BaseModel):
    total: int
    por_estado: dict[Estado, int]
    conflitos: list[Conflito]
    registros_conflitantes: list[Evidencia]
    limitacoes: list[str]


class AplicacaoProduto(BaseModel):
    id: str
    caracteristica: str
    evidencias: list[str]
    resultado_observado: str
    interpretacao: str
    possivel_aplicacao: str
    hipotese_a_testar: str
    limitacao: str
    informacao_adicional: str


class AplicacoesProduto(BaseModel):
    aplicacoes: list[AplicacaoProduto]
    evidencias: list[Evidencia]


class IndicadorDerivado(BaseModel):
    id: str
    natureza: Literal["derivado"] = "derivado"
    descricao: str
    metodo: str
    catalogo: list[VinculoCatalogo]


class CatalogoIndicadores(BaseModel):
    pares_tabela_campo_originais: int = 255
    campos_originais_freire: int = 188
    indicadores_derivados: list[IndicadorDerivado]
