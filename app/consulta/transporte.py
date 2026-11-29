"""Transporte de leitura com destinos fixos e limites por processo."""
from collections import defaultdict, deque
from datetime import datetime, timezone
from threading import Lock
from time import monotonic, sleep
import json

import requests

DESTINOS = {
    "off_busca": ("https://world.openfoodfacts.net/api/v2/search", 8),
    "off_produto": ("https://world.openfoodfacts.org/api/v2/product/", 45),
}
AGENTE = "BioDessert-DataHub/2.2 (https://github.com/gabriellamacedoc/BioDessert-DataHub)"
TAMANHO_MAXIMO = 2_000_000
_janelas = defaultdict(deque)
_locks = {destino: Lock() for destino in DESTINOS}


class FalhaFonte(Exception):
    def __init__(self, motivo, estado="indisponivel", espera=None):
        super().__init__(motivo)
        self.estado = estado
        self.espera = espera


def agora():
    return datetime.now(timezone.utc)


def _reservar(destino, limite):
    janela = _janelas[destino]
    instante = monotonic()
    while janela and instante - janela[0] >= 60:
        janela.popleft()
    if len(janela) >= limite:
        raise FalhaFonte("Limite da prévia atingido para esta fonte.", "limite", 60)
    janela.append(instante)


def _ler_json(resposta):
    dados = bytearray()
    inicio = monotonic()
    for bloco in resposta.iter_content(65536):
        dados.extend(bloco)
        if len(dados) > TAMANHO_MAXIMO:
            raise FalhaFonte("Resposta da fonte excede o limite de tamanho.")
        if monotonic() - inicio > 8:
            raise FalhaFonte("A fonte demorou para completar a resposta.", "timeout")
    try:
        obj = json.loads(dados)
    except (ValueError, UnicodeError) as erro:
        raise FalhaFonte("A fonte não devolveu um JSON válido.") from erro
    if not isinstance(obj, dict):
        raise FalhaFonte("Formato inesperado na resposta da fonte.")
    return obj


def consultar(destino, params, *, codigo=None):
    url, limite = DESTINOS[destino]
    if codigo is not None:
        if destino != "off_produto" or not codigo.isascii() or not codigo.isdecimal() or not 8 <= len(codigo) <= 24:
            raise ValueError("Código de barras inválido.")
        url += codigo
    if not _locks[destino].acquire(blocking=False):
        raise FalhaFonte("Outra consulta a esta fonte está em andamento.", "limite", 2)
    try:
        for tentativa in range(2):
            _reservar(destino, limite)
            try:
                with requests.get(url, params=params, headers={"User-Agent": AGENTE, "Accept": "application/json"},
                                  timeout=(3, 6), allow_redirects=False, stream=True) as resposta:
                    status = resposta.status_code
                    if status == 404 and destino == "off_produto":
                        return {"status": 0}
                    if status == 429:
                        espera = resposta.headers.get("Retry-After", "")
                        raise FalhaFonte("Limite informado pela fonte. Aguarde antes de tentar novamente.", "limite",
                                        min(int(espera), 3600) if espera.isascii() and espera.isdigit() and len(espera) < 8 else None)
                    if status in (401, 403):
                        raise FalhaFonte("A fonte recusou acesso. Nenhuma tentativa de contorno foi feita.", "acesso_negado")
                    if status in (502, 503, 504) and tentativa == 0:
                        sleep(0.2)
                        continue
                    if status != 200:
                        raise FalhaFonte(f"A fonte respondeu com HTTP {status}.")
                    return _ler_json(resposta)
            except requests.Timeout as erro:
                raise FalhaFonte("A fonte demorou além do limite da consulta.", "timeout") from erro
            except requests.ConnectionError as erro:
                if tentativa == 0:
                    sleep(0.2)
                    continue
                raise FalhaFonte("A conexão com a fonte falhou.") from erro
            except requests.RequestException as erro:
                raise FalhaFonte("Falha ao receber a resposta da fonte.") from erro
    finally:
        _locks[destino].release()
