from fastapi import HTTPException, Request


def sem_parametros(request: Request):
    if request.query_params:
        raise HTTPException(422, "Este endpoint não aceita parâmetros de consulta.")


def sem_repetidos(request: Request):
    nomes = [nome for nome, _ in request.query_params.multi_items()]
    if len(nomes) != len(set(nomes)):
        raise HTTPException(422, "Cada filtro ou parâmetro pode ocorrer apenas uma vez.")
