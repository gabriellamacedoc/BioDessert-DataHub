from fastapi import APIRouter, Depends

from app.amazon.rotas import nao_armazenar
from app.frente_c.modelos import VisaoGeral
from app.frente_c.servico import consultar_visao_geral
from app.parametros import sem_parametros

router = APIRouter(prefix="/frente-c")


@router.get(
    "/visao-geral", dependencies=[Depends(sem_parametros), Depends(nao_armazenar)],
    summary="Consultar os principais resultados da Frente C",
    description=("Consulta local para a página inicial. A POF usa o recorte conservador nacional. "
                 "Freire e Kowalska mantêm suas unidades, amostras e referências. "
                 "Cada fonte tem seu próprio domínio e a rota não recebe filtros."),
    responses={503: {"description": "Todas as fontes estão indisponíveis."}},
)
def visao_geral() -> VisaoGeral:
    return consultar_visao_geral()
