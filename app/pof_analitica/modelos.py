from typing import Literal

from pydantic import BaseModel, Field

from app.routes.pof import Filtros

Recorte = Literal["conservador", "incerto"]
Dimensao = Literal["total", "categoria", "produto", "regiao", "uf", "faixa", "situacao",
                   "forma", "monetariedade", "contexto", "modulo"]


class Selecao(Filtros):
    recorte: Recorte = "conservador"
    codigo_produto: str | None = Field(None, pattern=r"^[0-9]{8}$")
    contexto: Literal["Alimentação no domicílio", "Alimentação fora do domicílio"] | None = None


class Agrupamento(Selecao):
    dimensao: Dimensao = "total"


class Geografia(Selecao):
    dimensao: Literal["regiao", "uf", "situacao"] = "regiao"


class Contexto(Selecao):
    dimensao: Literal["contexto", "modulo", "forma"] = "contexto"


class Metodologia(BaseModel):
    fonte: str
    edicao: str = "2024–2025"
    revisao: str = "2026-11-30"
    periodo_valores: str = "Mensalizado pelo fator oficial de anualização do registro."
    valor_mensal: str = "Σ[(valor deflacionado em centavos / 100) × fator anual / 12 × PESO_FINAL]."
    monetariedade: str = "V9002 de 1 a 6: monetária, de 7 a 11: não monetária, 12: outra."
    dominio: str = "Todas as UCs compatíveis com UF, região, situação e renda, incluindo UCs sem registro."
    ocorrencia: str = "Soma do PESO_FINAL das UCs distintas com registro, dividida pelo peso do domínio."
    limites: str = ("Ocorrência durante a observação dos instrumentos. Valores não informam preço unitário, "
                    "faturamento, tamanho integral do mercado, preferência ou consumo individual.")
    precisao: Literal["nao_determinada"] = "nao_determinada"


class Indicadores(BaseModel):
    grupo: str
    rotulo: str
    registros_amostrais: int
    ucs_distintas_com_registro: int
    ucs_amostrais_dominio: int
    ucs_ponderadas_dominio: float = Field(description="Soma do PESO_FINAL de todas as UCs do domínio.")
    ucs_ponderadas_com_registro: float = Field(description="Soma do peso das UCs distintas com registro.")
    proporcao_ponderada_ucs_com_registro: float | None = Field(description="Proporção de 0 a 1. Nula em domínio vazio.")
    valor_mensal_expandido_rs: float
    valor_monetario_mensal_expandido_rs: float
    valor_nao_monetario_mensal_expandido_rs: float
    valor_outras_formas_mensal_expandido_rs: float
    valor_medio_mensal_aquisicao_por_uc_rs: float | None
    desembolso_medio_mensal_por_uc_rs: float | None
    participacao_categoria_no_valor: float | None = Field(
        description="Fração de 0 a 1 do recorte sob os mesmos filtros, exceto categoria. Só em agrupamento por categoria."
    )


class RespostaIndicadores(BaseModel):
    recorte: Recorte
    dimensao: Dimensao
    filtros: Selecao
    metodologia: Metodologia
    dados: list[Indicadores]


class CampoQualidade(BaseModel):
    campo: str
    preenchidos: int
    nulos: int
    textos_vazios: int
    registros_aplicaveis: int | None = Field(description="Nulo se a aplicabilidade exata não é identificável.")


class QualidadeRecorte(BaseModel):
    recorte: Recorte
    registros: int
    valores_correntes_informados: int
    valores_correntes_ausentes: int
    valores_correntes_ignorados: int
    valores_imputados: int
    valores_deflacionados_preenchidos: int
    campos: list[CampoQualidade]


class QualidadeRenda(BaseModel):
    ucs_amostrais_dominio: int
    ucs_com_renda_ausente: int
    ucs_com_renda_zero: int
    ucs_com_renda_negativa: int


class RespostaQualidade(BaseModel):
    filtros: Selecao
    metodologia: Metodologia
    recortes: list[QualidadeRecorte]
    renda_no_dominio: QualidadeRenda


class Composicao(BaseModel):
    grupo: Literal["dominio", "com_registro"]
    ucs: int
    ucs_com_moradores_vinculados: int
    moradores_vinculados: int
    media_amostral_moradores_por_uc_vinculada: float | None
    ucs_com_idades_completas: int
    ucs_com_idades_completas_e_menores: int
    proporcao_amostral_ucs_com_menores_entre_idades_completas: float | None


class RespostaPerfil(BaseModel):
    indicadores_por_faixa: RespostaIndicadores
    composicao_amostral: list[Composicao]
    interpretacao: str


class Precisao(BaseModel):
    status: Literal["nao_determinada"] = "nao_determinada"
    pesos_replicacao_no_original: int = 200
    metodo_identificado: str
    justificativa: str
    proximas_validacoes: list[str]
    erro_padrao: None = None
    coeficiente_de_variacao: None = None
    intervalo_de_confianca: None = None
    classificacao: None = None


class CampoOriginal(BaseModel):
    tabela: str
    campos: list[str]
    catalogo: str


class IndicadorDerivado(BaseModel):
    id: str
    nome_amigavel: str
    definicao: str
    formula: str
    unidade: str
    fonte: str
    campos_utilizados: list[CampoOriginal]
    denominador: str
    filtros_aplicaveis: list[str]
    finalidade_frente_c: str
    limitacoes: str
    nivel_acesso: Literal["local"] = "local"
    natureza: Literal["observado", "estimativa_pontual", "verificacao_metodologica"]


class CatalogoDerivado(BaseModel):
    pares_tabela_campo_originais: int = 255
    campos_originais_pof: int = 67
    indicadores_derivados: list[IndicadorDerivado]
