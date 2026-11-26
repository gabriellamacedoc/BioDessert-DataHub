import hashlib
import json
import re
from datetime import datetime, timezone


def criar_pasta_snapshot(raiz, versao, inicio=None):
    if not re.fullmatch(r"v?[0-9]+(?:\.[0-9]+)*", versao):
        raise ValueError("Use uma versão numérica, como v2.1.")
    inicio = inicio or datetime.now(timezone.utc)
    pasta = raiz / versao / f"{inicio:%Y-%m-%d}" / f"{inicio:%Y%m%dT%H%M%S.%fZ}"
    pasta.mkdir(parents=True, exist_ok=False)
    return pasta


def calcular_sha256(arquivo):
    with arquivo.open("rb") as origem:
        return hashlib.file_digest(origem, "sha256").hexdigest()


def salvar_json(arquivo, dados):
    temporario = arquivo.with_suffix(".tmp")
    with temporario.open("w", encoding="utf-8") as destino:
        json.dump(dados, destino, ensure_ascii=False, indent=4)
    temporario.replace(arquivo)


def finalizar_snapshot(pasta, dados, *, versao, fonte, anterior, sha256_anterior):
    arquivo = pasta / "snapshot.json"
    # Criação exclusiva para impedir a substituição de um snapshot finalizado.
    with arquivo.open("x", encoding="utf-8") as destino:
        json.dump(dados, destino, ensure_ascii=False, indent=4)
    manifesto = {
        "versao": versao,
        "data_extracao_utc": dados["data_extracao"],
        "fonte": fonte,
        "licenca": "ODbL",
        "arquivo": arquivo.name,
        "sha256": calcular_sha256(arquivo),
        "registros": len(dados["produtos"]),
        "consultas_registradas": len(dados["consultas"]),
        "falhas": dados["falhas"],
        "snapshot_anterior": {"arquivo": anterior.name, "sha256": sha256_anterior},
    }
    salvar_json(pasta / "manifesto.json", manifesto)
    return arquivo
