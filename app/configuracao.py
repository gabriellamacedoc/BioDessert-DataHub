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


def origens_cors() -> list[str]:
    """Aceita somente origens HTTPS explícitas, sem caminhos ou curingas."""
    import re
    from urllib.parse import urlsplit

    origens = [origem.strip() for origem in os.getenv("BIODESSERT_CORS_ORIGINS", "").split(",")
               if origem.strip()]
    for origem in origens:
        partes = urlsplit(origem)
        if (partes.scheme != "https" or origem != f"https://{partes.netloc}"
                or not re.fullmatch(r"[a-z0-9.-]+(?::[0-9]+)?", partes.netloc)
                or partes.port == 443):
            raise ValueError("BIODESSERT_CORS_ORIGINS deve listar origens HTTPS canônicas separadas por vírgula.")
    return origens
