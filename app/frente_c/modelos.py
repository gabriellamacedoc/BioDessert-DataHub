from typing import Literal

from pydantic import BaseModel, Field

Base = Literal["pof", "freire", "kowalska", "fcq", "amazon"]
Tema = Literal["contexto_economico", "sabores", "ingredientes_funcionais",
               "motivacoes", "barreiras", "percepcoes", "consumo_declarado"]


class Fonte(BaseModel):
    id: Base
    nome: str
    referencia: str
    periodo_referencia: str | None
    dominio: str
    filtros_aplicados: dict[str, str]
    estado: Literal["disponivel", "indisponivel"]
    limitacoes: list[str]


class Denominador(BaseModel):
    valor: float
    unidade: str
    descricao: str


class Cartao(BaseModel):
    id: str
    titulo: str
    descricao: str
    fonte: Base = Field(description="Chave da ficha em fontes, com período, domínio e filtros.")
    resultado: int | float | None = Field(description="Zero é valor. Nulo indica ausência de valor para o cartão.")
    unidade: str
    tipo_medida: str
    denominador: Denominador | None
    estado_resultado: Literal["disponivel", "aproximado", "sem_registros", "indisponivel"]
    estado_validacao: str | None
    precisao_estatistica: Literal["nao_determinada"] | None = Field(
        description="Nula quando a medida não tem precisão amostral aplicável nesta camada."
    )
    margem_editorial: int | None = Field(description="Margem de leitura visual, sem sentido inferencial.")
    metodologia: str
    limitacao: str
    aplicacao_frente_c: str
    consulta_detalhada: str


class Secao(BaseModel):
    tema: Tema
    titulo: str
    fonte: Base
    estado: Literal["disponivel", "sem_registros", "indisponivel"]
    cartoes: list[Cartao]


class VisaoGeral(BaseModel):
    titulo: str
    nivel_acesso: Literal["local"] = "local"
    fontes: list[Fonte]
    secoes: list[Secao]
