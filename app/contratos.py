"""Contratos JSON das rotas legadas e dos metadados públicos."""

from typing import Literal, NotRequired, TypedDict

from app.services.pof_publica import CategoriaPublica


class Variavel(TypedDict):
    base: str
    tabela: str
    nome: str
    tipo: str
    descricao: str
    unidade: str | None
    validos: int
    ausentes: int
    origem: NotRequired[str | None]
    obrigatorio: NotRequired[bool]
    cobertura: NotRequired[float]


class Fonte(TypedDict):
    id: Literal["pof", "freire"]
    nome: str
    referencia: str
    metodo: str
    contribuicao: str
    limite: str


class Fontes(TypedDict):
    bases: list[Fonte]
    avaliacoes: str
    variaveis: list[Variavel]


class EstudoFreire(TypedDict):
    id: int
    doi: str
    fonte: str
    titulo: str
    autores: str
    ano: int
    revista: str
    referencia: str
    amostra: int
    respostas_iniciais: int
    excluidas: int
    perguntas: int
    periodo: str
    metodologia: str
    palavras_distintas: int
    ocorrencias: int
    status_validacao: str
    observacoes: str
    microdados: str
    reutilizacao: str
    apendices: str


class ResultadoFreire(TypedDict):
    id: int
    id_estudo: int
    categoria: str
    variavel: str
    descricao: str | None
    frequencia_absoluta: int | None
    percentual: float | None
    unidade: str | None
    denominador: int | None
    pagina: int
    tabela_figura: str
    metodo_extracao: str
    status_validacao: str
    observacoes: str | None
    doi: str
    fonte: str
    frequencia_aproximada: int | None
    incerteza_aproximada: int | None


class ClasseFreire(ResultadoFreire):
    termos_associados: str
    necessidades: str
    preferencias: str
    motivacoes: str
    implicacoes_produto: str


class TabelasFreire(TypedDict):
    estudos_cientificos: list[EstudoFreire]
    perfil_demografico: list[ResultadoFreire]
    preferencias_sabores: list[ResultadoFreire]
    ingredientes_funcionais_preferidos: list[ResultadoFreire]
    motivacoes_consumo: list[ResultadoFreire]
    barreiras_consumo: list[ResultadoFreire]
    classes_tematicas: list[ClasseFreire]
    habitos_consumo: list[ResultadoFreire]
    limitacoes_estudos: list[ResultadoFreire]
    evidencias_qualitativas: list[ResultadoFreire]


class Preferencias(TypedDict):
    fonte: str
    registros: int
    tabelas: TabelasFreire


class Arquivo(TypedDict):
    arquivo: str
    bytes: int


class Original(Arquivo):
    url: str
    atualizacao_indice_ibge: str
    sha256: str
    conteudo_zip: NotRequired[list[Arquivo]]


class Metadados(TypedDict):
    fonte: str
    edicao: str
    revisao: str
    metodologia: dict[str, str]


class MetadadosLocais(Metadados):
    modo: Literal["local"]
    originais: list[Original]
    validacao: dict[str, int | dict[str, int]]
    variaveis: list[Variavel]


class MetadadosPublicos(Metadados):
    modo: Literal["publico"]
    publicacao: dict[str, str]


class Publicacao(TypedDict):
    revisao: str
    categorias: list[CategoriaPublica]
    metodologia: dict[str, str]


class Opcao(TypedDict):
    codigo: str
    descricao: str


class Forma(TypedDict):
    codigo: int
    descricao: str
    monetaria: Literal[0, 1] | None


class Opcoes(TypedDict):
    categorias: list[str]
    regioes: dict[str, dict[str, str]]
    faixas: list[Opcao]
    situacoes: dict[str, str]
    formas: list[Forma]
    modulos: dict[str, str]


class Aquisicao(TypedDict):
    id: str
    modulo: str
    v9001: str
    produto: str
    categoria: str
    contexto: str
    uf: str
    regiao: str
    situacao: str
    faixa: str
    v9002: int
    forma: str
    valor_corrente: float | None
    valor_deflacionado: float
    estado_valor_corrente: str
    imputado: Literal[0, 1]


class PaginaAquisicoes(TypedDict):
    total: int
    limite: int
    offset: int
    metodologia: dict[str, str]
    dados: list[Aquisicao]


class Perfil(TypedDict):
    unidades_com_registro: int
    moradores_vinculados_as_ucs: int | None
    media_amostral_moradores_por_uc: float | None
    media_amostral_renda_mensal_uc_rs: float | None
    ucs_com_renda_disponivel: int
    ucs_com_menores_identificados: int | None


class RespostaPerfil(TypedDict):
    metodologia: dict[str, str]
    dados: Perfil


class Indicador(TypedDict):
    grupo: str | int
    registros_amostrais: int
    ucs_com_registro: int
    ucs_amostrais_dominio: int
    despesa_mensal_expandida_rs: float
    despesa_media_mensal_por_uc_rs: float


class RespostaIndicadores(TypedDict):
    metodologia: dict[str, str]
    dados: list[Indicador]


Painel = TypedDict("Painel", {
    "categorias": list[Indicador],
    "geografia": list[Indicador],
    "comparacoes-regionais": list[Indicador],
    "faixas-renda": list[Indicador],
    "formas-aquisicao": list[Indicador],
    "situacao-domiciliar": list[Indicador],
    "indicadores": list[Indicador],
    "perfil": Perfil,
})


class RespostaPainel(TypedDict):
    metodologia: dict[str, str]
    dados: Painel
