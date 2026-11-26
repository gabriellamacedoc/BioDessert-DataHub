from unicodedata import combining, normalize

from sqlalchemy import func


def normalizar_texto(valor):
    if valor is None:
        return None
    texto = normalize("NFD", valor.casefold())
    sem_acentos = "".join(letra for letra in texto if not combining(letra))
    return " ".join(sem_acentos.split())


def filtro_textual(coluna, valor, *, parcial=False):
    termo = normalizar_texto(valor)
    if not termo:
        return None
    texto = func.biodessert_normalizar(coluna)
    if parcial:
        return func.instr(texto, termo) > 0
    return texto == termo


def filtros_recorte(produto, relevancia, categoria_final):
    filtros = (
        filtro_textual(produto.relevancia_pesquisa, relevancia),
        filtro_textual(produto.categoria_final, categoria_final),
    )
    return [filtro for filtro in filtros if filtro is not None]
