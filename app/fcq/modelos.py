from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Dimensao = Annotated[str, Field(min_length=1, max_length=80,
                                description="ID de dimensão original (orig_…) ou depositada (dep_…).")]
Item = Annotated[str, Field(min_length=1, max_length=24, description="Coluna bruta FCQ#n ou chave fcq_NN.")]
Mapa = Literal["aproximado", "indisponivel"]


class Paginacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limite: int = Field(100, ge=1, le=500)
    offset: int = Field(0, ge=0)


class FiltrosItem(Paginacao):
    item: Item | None = None
    dimensao: Dimensao | None = None
    estado_validacao: Mapa | None = None


class FiltrosRespostas(FiltrosItem):
    ordem: Literal["original", "frequencia_desc"] = "original"


class FiltrosEstatisticas(FiltrosItem):
    escopo: Literal["item_bruto", "escore_depositado", "perfil_bruto"] | None = None
    ordem: Literal["original", "media_desc"] = "original"


class FiltrosEscores(Paginacao):
    dimensao: Dimensao | None = None
    ordem: Literal["original", "frequencia_desc"] = "original"


class FiltrosRanking(Paginacao):
    dimensao: Dimensao | None = None


class FiltrosDimensoes(Paginacao):
    dimensao: Dimensao | None = None
    estrutura: Literal["original", "depositada"] | None = None


class FiltrosDemografia(Paginacao):
    sexo: Literal["0", "1", "2"] | None = None
    faixa_etaria: Literal["<18", "18–34", "35–59", "60+", "ausente"] | None = None
    estado_civil: Literal["0", "1", "2", "3"] | None = None
    filhos: Literal["0", "1", "ausente"] | None = None
    escolaridade: Literal["0", "1", "2", "3", "4", "5"] | None = None
    renda: Literal["0", "1", "2", "3", "4", "ausente"] | None = None


class FiltrosPerfil(FiltrosDemografia):
    estado_validacao: Literal["conferido", "aproximado", "indisponivel", "ausente", "observado", "conflitante"] | None = None


class FiltrosCruzamentos(FiltrosDemografia, FiltrosItem):
    estrato: Literal["sexo", "faixa_etaria", "estado_civil", "filhos", "escolaridade", "renda"] | None = Field(
        None, description="Restringe todas as páginas a uma única dimensão demográfica."
    )
    ordem: Literal["original", "media_desc"] = "original"


class FiltrosAuditoria(Paginacao):
    estado_validacao: Literal["conferido", "aproximado", "conflitante", "indisponivel"] | None = None


class FiltrosDicionario(Paginacao):
    tabela: str | None = Field(None, min_length=1, max_length=80)
    objeto: Literal["table", "view"] | None = None


class Pagina(BaseModel):
    fonte: Literal["fcq"] = "fcq"
    total: int
    limite: int
    offset: int
    dados: list[dict]
    denominador: str | None = None
    nota: str | None = None
