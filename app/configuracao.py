import os
from typing import Literal

Modo = Literal["local", "publico"]


def modo_execucao(modo: Modo | None = None) -> Modo:
    valor = os.getenv("BIODESSERT_MODO", "publico") if modo is None else modo
    match valor:
        case "local":
            return "local"
        case "publico":
            return "publico"
        case _:
            raise ValueError("BIODESSERT_MODO deve ser local ou publico.")
