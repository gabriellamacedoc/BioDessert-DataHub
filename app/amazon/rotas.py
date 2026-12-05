from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.amazon import modelos as m, repositorio, servico
from app.parametros import sem_parametros, sem_repetidos

def nao_armazenar(response: Response):
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/amazon", dependencies=[Depends(nao_armazenar)], responses={503: {"description": "Acervo local da Amazon indisponível"}})


@router.get("/resumo", dependencies=[Depends(sem_parametros)], summary="Inventário e indicadores da Amazon Reviews 2023")
def resumo() -> m.Resumo:
    with repositorio.conectar() as db:
        return servico.resumo(db)


@router.get("/metodologia", dependencies=[Depends(sem_parametros)], summary="Escopo, versões, limitações e condições de acesso")
def metodologia() -> m.Metodologia:
    with repositorio.conectar() as db:
        return servico.metodologia(db)


def lista(rota, funcao, filtros, resultado, titulo, descricao):
    @router.get(f"/{rota}", name=f"amazon_{rota}", dependencies=[Depends(sem_repetidos)],
                response_model=m.Pagina[resultado], summary=titulo, description=descricao)
    def consultar(selecao: Annotated[filtros, Query()]):
        with repositorio.conectar() as db:
            return funcao(db, selecao)


lista("produtos", servico.produtos, m.FiltrosProduto, m.Produto | m.CategoriaProduto,
      "Consultar famílias e categorias", "A classificação é por família. Categorias podem se sobrepor.")
lista("caracteristicas", servico.caracteristicas, m.FiltrosComerciais, m.Fato,
      "Consultar fatos comerciais, ingredientes, alegações e restrições",
      "O filtro grupo seleciona, entre outros, marca e fabricante. As alegações são declarações comerciais.")
lista("avaliacoes", servico.avaliacoes, m.FiltrosNotas, m.Contagem,
      "Contar avaliações por nota, família, variante ou ano",
      "Disponibiliza contagens e base elegível. ASINs iguais ao pai são mantidos.")
lista("percepcoes", servico.percepcoes, m.FiltrosPercepcao, m.Percepcao,
      "Distribuir percepções por atributo e polaridade",
      "Inclui atributos sensoriais, aceitação, recompra, recomendação, preço e custo-benefício. "
      "Polaridade da etapa 5 é automatizada, inclusive na seleção de avaliações revisadas individualmente.")
lista("experiencias", servico.experiencias, m.FiltrosExperiencia, m.Experiencia,
      "Contar sinais de motivos, reclamações e sugestões",
      "Conta avaliações distintas por tipo, sem devolver textos individuais.")
lista("beneficios", servico.beneficios, m.FiltrosAvaliacao, m.Beneficio,
      "Contar relatos de benefícios adjudicados", "Adjudicação individual sem validação de eficácia clínica.")
lista("dicionario", servico.dicionario, m.FiltrosDicionario, m.Campo,
      "Consultar dicionário homologado de tabelas e visões", "Cobertura calculada na etapa 6 sobre valores não nulos.")


@router.get(
    "/qualidade", dependencies=[Depends(sem_repetidos)],
    summary="Consultar métricas de validação, cobertura e auditoria de polaridade",
    description="A seção seleciona um contrato de resposta específico, identificado por secao.",
)
def qualidade(selecao: Annotated[m.FiltrosQualidade, Query()]) -> m.RespostaQualidade:
    with repositorio.conectar() as db:
        return servico.qualidade(db, selecao)
