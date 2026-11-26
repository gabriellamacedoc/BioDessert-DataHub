from fastapi import APIRouter, HTTPException

from app.services.evidencias import BANCO, SECOES, ler_evidencias

router = APIRouter(prefix="/evidencias", tags=["Evidências científicas"])


def consultar_evidencias():
    if not BANCO.is_file():
        raise HTTPException(503, "Gere a base com python -m scripts.integrar_freire_2026.")
    return ler_evidencias()


@router.get("/estudos")
def estudos():
    return consultar_evidencias()["estudos_cientificos"]


@router.get("/estudos/{id}")
def estudo(id: int):
    item = next((item for item in estudos() if item["id"] == id), None)
    if item is None:
        raise HTTPException(404, "Estudo não encontrado.")
    return item


def rota_secao(tabela):
    def consultar():
        return consultar_evidencias()[tabela]

    return consultar


for secao, tabela in SECOES.items():
    router.add_api_route(f"/{secao}", rota_secao(tabela), methods=["GET"], name=tabela)


@router.get("/resumo")
def resumo():
    dados = consultar_evidencias()
    return {
        "estudos": dados["estudos_cientificos"],
        "secoes": {secao: dados[tabela] for secao, tabela in SECOES.items()},
        "nota": "Resultados agregados e qualitativos. Menções e percentuais do corpus têm unidades distintas.",
    }
