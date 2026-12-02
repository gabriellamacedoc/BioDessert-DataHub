"""Validação visual e funcional no Chrome via DevTools, sem dependências externas.

Pré-requisito: prévia local em 127.0.0.1:8008. As instâncias públicas e de falha
são iniciadas temporariamente. As capturas ficam em data/previa-etapa5/.
"""
import base64
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

RAIZ = Path(__file__).resolve().parents[1]
CAPTURAS = RAIZ / "data/previa-etapa5"
CHROME = os.environ.get("CHROME_BIN", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PAGINAS = ("inicio", "mercado", "preferencias", "comportamento", "oportunidades", "dados")


def esperar(operacao, timeout=20):
    limite = time.monotonic() + timeout
    while time.monotonic() < limite:
        try:
            resultado = operacao()
        except OSError:
            resultado = False
        if resultado:
            return resultado
        time.sleep(.07)
    raise AssertionError("Não foi possível confirmar a condição no tempo previsto.")


def porta_livre():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def processo(args, env=None):
    proc = subprocess.Popen(args, cwd=RAIZ, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        yield proc
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def abrir_json(url):
    with urlopen(url, timeout=1) as resposta:
        return json.load(resposta)


class Chrome:
    def __init__(self, endereco):
        url = urlsplit(endereco)
        self.sock = socket.create_connection((url.hostname, url.port), timeout=30)
        self.wire = self.sock.makefile("rb")
        self.index = 0
        self.eventos = []
        chave = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {url.path} HTTP/1.1\r\nHost: {url.netloc}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {chave}\r\n"
                           "Sec-WebSocket-Version: 13\r\n\r\n").encode())
        assert b"101" in self.wire.readline()
        while self.wire.readline() not in (b"\r\n", b""):
            pass

    def close(self):
        self.wire.close()
        self.sock.close()

    def enviar(self, codigo, dados):
        tamanho = len(dados)
        mascara = os.urandom(4)
        if tamanho < 126:
            header = bytes([0x80 | codigo, 0x80 | tamanho])
        elif tamanho < 65536:
            header = bytes([0x80 | codigo, 0xfe]) + struct.pack("!H", tamanho)
        else:
            header = bytes([0x80 | codigo, 0xff]) + struct.pack("!Q", tamanho)
        self.sock.sendall(header + mascara + bytes(c ^ mascara[i % 4] for i, c in enumerate(dados)))

    def receber(self):
        partes = []
        while True:
            header = self.wire.read(2)
            if len(header) != 2:
                raise ConnectionError("Chrome fechou a sessão.")
            first, tamanho = header
            if tamanho == 126:
                tamanho, = struct.unpack("!H", self.wire.read(2))
            elif tamanho == 127:
                tamanho, = struct.unpack("!Q", self.wire.read(8))
            dados = self.wire.read(tamanho)
            codigo = first & 0x0f
            if codigo == 8:
                raise ConnectionError("Chrome fechou a sessão.")
            if codigo == 9:
                self.enviar(10, dados)
                continue
            if codigo == 10:
                continue
            partes.append(dados)
            if first & 0x80:
                return json.loads(b"".join(partes))

    def chamar(self, metodo, **params):
        self.index += 1
        self.enviar(1, json.dumps({"id": self.index, "method": metodo, "params": params}).encode())
        while True:
            resposta = self.receber()
            if resposta.get("id") == self.index:
                if "error" in resposta:
                    raise AssertionError(resposta["error"])
                return resposta.get("result", {})
            self.eventos.append(resposta)

    def js(self, expression):
        resposta = self.chamar("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in resposta:
            raise AssertionError(resposta["exceptionDetails"])
        return resposta["result"].get("value")

    def aguardar(self, expression):
        try:
            return esperar(lambda: self.js(expression))
        except AssertionError as erro:
            raise AssertionError(expression) from erro


def servidor(stack, modo, pof_ausente=False):
    porta = porta_livre()
    env = {**os.environ, "BIODESSERT_MODO": modo}
    if pof_ausente:
        env["BIODESSERT_POF_DB_PATH"] = str(RAIZ / "data/inexistente-dashboard.sqlite3")
    stack.enter_context(processo([sys.executable, "-B", "-m", "uvicorn", "app.main:app",
                                  "--host", "127.0.0.1", "--port", str(porta)], env))
    base = f"http://127.0.0.1:{porta}"
    esperar(lambda: abrir_json(base + "/pof/metadados"))
    return base


def navegar(chrome, origem, pagina, modo):
    chrome.chamar("Page.navigate", url=origem + "/#" + pagina)
    chrome.aguardar(f"location.origin === {json.dumps(origem)} && "
                    f"document.querySelector('#modo')?.textContent === 'Modo {modo}' && "
                    f"document.querySelector('#{pagina}')?.hidden === false && "
                    f"!document.querySelector('#{pagina} [aria-busy=true]')")
    assert chrome.js("document.documentElement.scrollWidth <= innerWidth + 1")
    assert chrome.js("document.querySelector('#navegacao [aria-current=page]')?.hash") == "#" + pagina


def capturar(chrome, nome):
    dados = chrome.chamar("Page.captureScreenshot", format="png", fromSurface=True)["data"]
    (CAPTURAS / f"{nome}.png").write_bytes(base64.b64decode(dados))



def razao_contraste(fundo, texto):
    def luminancia(cor):
        if len(cor) == 4:
            cor = "#" + "".join(c * 2 for c in cor[1:])
        rgb = [int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
        return sum(c * peso for c, peso in zip(linear, (.2126, .7152, .0722)))

    escuro, claro = sorted((luminancia(fundo), luminancia(texto)))
    return (claro + .05) / (escuro + .05)


def validar_contraste(chrome):
    for fundo, texto in (("--white", "--ink"), ("--paper", "--muted"), ("--white", "--green"),
                         ("--green", "--white"), ("--dark", "--white")):
        cores = chrome.js(f"""[{json.dumps(fundo)}, {json.dumps(texto)}].map(
            cor => getComputedStyle(document.documentElement).getPropertyValue(cor).trim())""")
        assert razao_contraste(*cores) >= 4.5, (fundo, texto, cores)

def validar_local(chrome, base):
    navegar(chrome, base, "inicio", "local")
    validar_contraste(chrome)
    assert chrome.js("document.querySelector('.skip').hash === '#conteudo'")
    pof = abrir_json(base + "/pof/analitica/resumo-economico")["dados"][0]
    bruto = str(pof["valor_medio_mensal_aquisicao_por_uc_rs"]).replace(".", ",").ljust(5, "0")
    assert bruto in chrome.js("document.querySelector('#visao').innerText")
    navegar(chrome, base, "mercado", "local")
    assert chrome.js("document.querySelector('[name=codigo_produto]').closest('details').open === false")
    assert chrome.js("[...document.querySelectorAll('#filtros > .filter-grid select')].map(el => el.name).join(',')") == "categoria,regiao,uf"
    chrome.js("""document.querySelector('[name=regiao]').value='Nordeste';
                 document.querySelector('[name=regiao]').dispatchEvent(new Event('change'));
                 document.querySelector('[name=uf]').value='26';
                 document.querySelector('#filtros').requestSubmit();""")
    chrome.aguardar("!document.querySelector('#mercado [aria-busy=true]') && document.querySelector('#filtros-ativos').innerText.includes('Nordeste')")
    chrome.js("document.querySelector('#dimensao-mercado').value='monetariedade'; document.querySelector('#dimensao-mercado').dispatchEvent(new Event('change'));")
    chrome.aguardar("document.querySelector('#comparacao').innerText.includes('Monetária')")
    chrome.js("document.querySelector('#filtros').reset(); document.querySelector('#detalhe-incerto').open=true")
    chrome.aguardar("document.querySelector('#registros-incerto').innerText.includes('636')")
    chrome.js("document.querySelector('#registros-incerto [data-offset=\"20\"]').click()")
    chrome.aguardar("document.querySelector('#registros-incerto').innerText.includes('21–40')")
    chrome.js("document.querySelector('#registros-incerto [data-sort]').click()")
    assert chrome.js("document.querySelector('#registros-incerto th[aria-sort=ascending]') !== null")
    navegar(chrome, base, "preferencias", "local")
    sabores = abrir_json(base + "/freire/sabores?ordem=frequencia_desc")["evidencias"]
    assert chrome.js("document.querySelectorAll('#preferencias-corpo .surface:first-child .bar-chart li').length") == len(sabores)
    assert chrome.js("document.querySelector('#preferencias-corpo .bar-chart li strong').innerText") == str(sabores[0]["valor_exato"])
    chrome.js("document.querySelector('#preferencias-corpo .evidence summary').click()")
    assert chrome.js("document.querySelector('#preferencias-corpo .evidence[open]').innerText.includes('Tabela 2')")
    navegar(chrome, base, "comportamento", "local")
    assert chrome.js("document.querySelector('#comportamento-corpo').innerText.includes('Fig. 6F')")
    chrome.js("[...document.querySelectorAll('#comportamento-corpo summary')].find(el => "
              "el.innerText === 'Consultar perfil da amostra').click()")
    assert chrome.js("document.querySelector('#comportamento-corpo').innerText.includes('Figura 6E')")
    chrome.js("""document.querySelector('#avaliacoes').open=true;
                 document.querySelector('#reviews textarea').value='Exemplo sintético: gostei do sabor e da textura.';
                 document.querySelector('#reviews input').checked=true;
                 document.querySelector('#reviews').requestSubmit();""")
    chrome.aguardar("document.querySelector('#resultado table')?.innerText.includes('sabor')")
    navegar(chrome, base, "oportunidades", "local")
    assert chrome.js("document.querySelectorAll('#oportunidades-corpo .surface').length") == 8
    navegar(chrome, base, "dados", "local")
    chrome.js("document.querySelector('[data-tab=dicionario]').click()")
    chrome.aguardar("document.querySelector('#catalogo-resultados')?.innerText.includes('255 campos')")
    inventario = chrome.js("document.querySelector('#inventario-fontes').innerText")
    for trecho in ("67 campos", "188 campos", "20.130 registros", "636 de classificação incerta", "84 registros"):
        assert trecho in inventario, inventario
    assert chrome.js("document.querySelectorAll('[data-prioridade]').length") == 4
    chrome.js("document.querySelector('[data-prioridade=analitico_prioritario]').click()")
    assert chrome.js("document.querySelector('#catalogo-resultados').innerText.includes('28 campos')")
    assert chrome.js("document.querySelector('[data-prioridade=analitico_prioritario]').getAttribute('aria-pressed')") == "true"
    chrome.js("""const f=document.querySelector('#catalogo-filtros');f.elements.prioridade.value='';
                 f.elements.busca.value='Valor Corrente';
                 f.elements.busca.dispatchEvent(new Event('input',{bubbles:true}));""")
    assert chrome.js("document.querySelector('#catalogo-resultados').innerText.includes('valor_corrente')")
    for tab in ("derivados", "qualidade", "limites", "api"):
        chrome.js(f"document.querySelector('[data-tab={tab}]').click()")
        chrome.aguardar("!document.querySelector('#dados-corpo[aria-busy=true], #dados-corpo [aria-busy=true]')")
        assert not chrome.js("document.querySelector('#dados-corpo .error') !== null")
    chrome.js("document.querySelector('#guia-link').click()")
    assert chrome.js("document.querySelector('#guia-api').open")


def main():
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    local = "http://127.0.0.1:8008"
    with ExitStack() as stack:
        publico = servidor(stack, "publico")
        falha = servidor(stack, "local", pof_ausente=True)
        perfil = stack.enter_context(tempfile.TemporaryDirectory(prefix="biodessert-chrome-", ignore_cleanup_errors=True))
        debug = porta_livre()
        stack.enter_context(processo([CHROME, "--headless=new", "--disable-gpu", "--no-first-run",
                                     "--disable-background-networking", f"--user-data-dir={perfil}",
                                     f"--remote-debugging-port={debug}", "about:blank"]))
        aba = esperar(lambda: abrir_json(f"http://127.0.0.1:{debug}/json/list"))[0]
        chrome = Chrome(aba["webSocketDebuggerUrl"])
        stack.callback(chrome.close)
        for dominio in ("Page", "Runtime", "Network", "Log"):
            chrome.chamar(dominio + ".enable")
        for largura, altura, tipo in ((1440, 1000, "desktop"), (390, 900, "celular")):
            chrome.chamar("Emulation.setDeviceMetricsOverride", width=largura, height=altura,
                          deviceScaleFactor=1, mobile=tipo == "celular")
            for i, pagina in enumerate(PAGINAS, 1):
                navegar(chrome, local, pagina, "local")
                assert not chrome.js(f"document.querySelector('#{pagina} .error') !== null")
                capturar(chrome, f"{i:02d}-{pagina}-{tipo}")
            for pagina in (p for p in PAGINAS if p != "oportunidades"):
                navegar(chrome, publico, pagina, "público")
                assert chrome.js("[...document.querySelectorAll('[data-local]')].every(el=>el.hidden)")
                assert not chrome.js(f"document.querySelector('#{pagina} .error') !== null")
            chrome.js("document.querySelector('[data-tab=dicionario]').click()")
            chrome.aguardar("document.querySelector('#catalogo-resultados')?.innerText.includes('188 campos')")
            assert chrome.js("document.querySelector('#catalogo-filtros [name=base] option[value=pof]') === null")
        chrome.chamar("Emulation.setDeviceMetricsOverride", width=1440, height=1000, deviceScaleFactor=1, mobile=False)
        validar_local(chrome, local)
        erros = [e for e in chrome.eventos if e.get("method") == "Runtime.exceptionThrown"
                 or (e.get("method") == "Log.entryAdded" and e["params"]["entry"]["level"] == "error")]
        assert not erros, erros
        consultas = {urlsplit(e["params"]["request"]["url"]).path for e in chrome.eventos
                     if e.get("method") == "Network.requestWillBeSent" and e["params"].get("type") == "Fetch"
                     and e["params"]["request"]["url"].startswith(publico + "/")}
        assert consultas == {"/pof/metadados", "/pof/publico", "/preferencias", "/fontes", "/dicionario"}, consultas
        navegar(chrome, falha, "inicio", "local")
        assert chrome.js("document.querySelector('#visao').innerText.includes('Fonte indisponível neste momento')")
        assert chrome.js("document.querySelector('#visao').innerText.includes('Morango')")
        navegar(chrome, falha, "mercado", "local")
        assert chrome.js("document.querySelector('#resumo-mercado [role=alert]') !== null")
        assert chrome.js("document.querySelector('#resumo-mercado button').innerText") == "Tentar novamente"
    print("Chrome: seis páginas locais e cinco públicas em 1440 e 390 px, interações, valores da API e falha parcial verificados.")


if __name__ == "__main__":
    main()
