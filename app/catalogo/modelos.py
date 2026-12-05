from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Base(StrEnum):
    POF = "pof"
    FREIRE = "freire"
    KOWALSKA = "kowalska"
    FCQ = "fcq"
    AMAZON = "amazon"


class Dimensao(StrEnum):
    PRODUTOS = "produtos_e_categorias"
    AQUISICAO = "aquisicao"
    MERCADO = "mercado_e_contexto_economico"
    SOCIOECONOMICO = "perfil_socioeconomico"
    GEOGRAFIA = "distribuicao_geografica"
    DEMOGRAFIA = "perfil_demografico"
    SENSORIAL = "preferencias_sensoriais"
    INGREDIENTES = "ingredientes_funcionais"
    HABITOS = "habitos_declarados"
    MOTIVACOES = "motivacoes"
    BARREIRAS = "barreiras"
    PERCEPCOES = "percepcoes"
    QUALITATIVAS = "evidencias_qualitativas"
    METODO = "metodologia_e_qualidade"
    TECNICOS = "campos_tecnicos"


class Prioridade(StrEnum):
    ANALITICO = "analitico_prioritario"
    COMPLEMENTAR = "complementar"
    METODOLOGICO = "metodologico"
    TECNICO = "tecnico"


class CategoriaAusencia(StrEnum):
    ESTRUTURAL = "estrutural"
    INDISPONIVEL = "indisponivel"
    SEM_ANOTACAO = "sem_anotacao"
    IGNORADO = "ignorado_na_fonte"
    NAO_DETERMINADO = "nao_determinado"


class FiltrosCatalogo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base: Base | None = None
    tabela: str | None = Field(default=None, min_length=1, max_length=80,
                               description="Nome técnico exato da tabela.")
    dimensao: Dimensao | None = None
    prioridade: Prioridade | None = None


class MetadadosCampo(BaseModel):
    nome_tecnico: str
    nome_amigavel: str
    descricao: str
    campo_original: str
    unidade: str
    dimensao: Dimensao
    prioridade: Prioridade
    finalidade_analitica: str
    aplicacao_frente_c: str
    limitacoes: str
    motivo_ausencia: str | None = None
    categorias_ausencia: tuple[CategoriaAusencia, ...] = Field(
        default=(), description="Causas possíveis no contexto da coluna, sem contagem por causa."
    )


class Variavel(MetadadosCampo):
    base: Base
    tabela: str
    fonte: str
    tipo: Literal["TEXT", "INTEGER", "REAL"]
    nivel_acesso: Literal["local", "agregado_publico"]
    total: int = Field(ge=0, description="Linhas da tabela de origem.")
    preenchidos: int = Field(ge=0, description="Linhas com valor semântico preenchido.")
    ausentes: int = Field(ge=0, description="Soma das linhas nulas e dos textos vazios.")
    percentual_preenchimento: float | None = Field(
        ge=0, le=100, description="Percentual de preenchimento. Nulo se a tabela estiver vazia."
    )
    distintos: int = Field(ge=0, description="Valores diferentes entre os preenchidos.")
    nulos: int = Field(ge=0, description="Linhas com NULL no SQLite.")
    textos_vazios: int = Field(ge=0, description="Textos vazios ou compostos só por espaços em branco.")
    zeros_numericos: int = Field(ge=0, description="Zeros numéricos incluídos entre os preenchidos.")


class ResumoCatalogo(BaseModel):
    tabelas: int = Field(description="Contagem de relações no contrato original, incluindo visões quando presentes.")
    tabelas_fisicas: int | None = Field(None, exclude_if=lambda v: v is None)
    visoes: int | None = Field(None, exclude_if=lambda v: v is None)
    campos: int
    por_base: dict[Base, int]
    por_dimensao: dict[Dimensao, int]
    por_prioridade: dict[Prioridade, int]


class RespostaCatalogo(BaseModel):
    resumo: ResumoCatalogo
    variaveis: list[Variavel]


def campo(nome, rotulo, origem, unidade, dimensao, prioridade, descricao, finalidade,
          aplicacao, limite, ausencia=None, categorias_ausencia=()):
    return MetadadosCampo(
        nome_tecnico=nome, nome_amigavel=rotulo, campo_original=origem, unidade=unidade,
        dimensao=dimensao, prioridade=prioridade, descricao=descricao,
        finalidade_analitica=finalidade, aplicacao_frente_c=aplicacao,
        limitacoes=limite, motivo_ausencia=ausencia, categorias_ausencia=categorias_ausencia,
    )
