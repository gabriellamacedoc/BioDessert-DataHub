"""Validação visual e funcional no Chrome via DevTools, sem dependências externas.

Use BIODESSERT_SITE_URL para testar a prévia local em outra porta.
As instâncias públicas e de falha são temporárias. Defina BIODESSERT_CAPTURAS
para salvar capturas em um diretório específico.
"""
import base64
import json
import os
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager, closing
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

from amazon_sintetica import banco_sintetico
from verificar_integracao_publica import verificar as verificar_api_publica

RAIZ = Path(__file__).resolve().parents[1]
CAPTURAS = os.environ.get("BIODESSERT_CAPTURAS")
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


def abrir_json(url, timeout=1):
    with urlopen(url, timeout=timeout) as resposta:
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


def servidor(stack, modo, pof_ausente=False, kowalska_ausente=False, fcq_ausente=False, amazon_banco=None):
    porta = porta_livre()
    env = {**os.environ, "BIODESSERT_MODO": modo}
    if pof_ausente:
        env["BIODESSERT_POF_DB_PATH"] = str(RAIZ / "data/inexistente-dashboard.sqlite3")
    comando = ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(porta)]
    if kowalska_ausente or fcq_ausente:
        fonte = "fcq" if fcq_ausente else "kowalska"
        comando = ["-c", f"from pathlib import Path; from app.{fonte} import repositorio; "
                   f"repositorio.BANCO = Path('data/inexistente-dashboard-{fonte}.sqlite3'); "
                   f"import uvicorn; uvicorn.run('app.main:app', host='127.0.0.1', port={porta})"]
    if amazon_banco is not None:
        env["BIODESSERT_AMAZON_DB_PATH"] = str(amazon_banco)
    stack.enter_context(processo([sys.executable, "-B", *comando], env))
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
    if CAPTURAS:
        dados = chrome.chamar("Page.captureScreenshot", format="png", fromSurface=True)["data"]
        (Path(CAPTURAS) / f"{nome}.png").write_bytes(base64.b64decode(dados))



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
    chrome.aguardar("document.querySelector('#catalogo-resultados')?.innerText.includes('860 campos')")
    inventario = chrome.js("document.querySelector('#inventario-fontes').innerText")
    for trecho in ("67 campos", "188 campos", "106 campos", "20.130 registros", "636 de classificação incerta", "84 registros"):
        assert trecho in inventario, inventario
    assert "168 campos" in inventario and "51 campos lógicos" in inventario
    assert chrome.js("document.querySelector('#dados-corpo').innerText.includes('74 tabelas físicas e 23 visões analíticas')")
    chrome.js("""(() => { const seletor=document.querySelector('#catalogo-filtros [name=base]');
        seletor.value='fcq'; seletor.dispatchEvent(new Event('input',{bubbles:true})); })()""")
    chrome.aguardar("document.querySelector('#catalogo-resultados').innerText.includes('168 campos')")
    chrome.js("document.querySelector('#fcq-campos-logicos').open=true")
    chrome.aguardar("document.querySelectorAll('#fcq-campos-logicos tbody tr').length === 51")
    chrome.js("""(() => { const seletor=document.querySelector('#catalogo-filtros [name=base]');
        seletor.value=''; seletor.dispatchEvent(new Event('input',{bubbles:true})); })()""")
    assert chrome.js("document.querySelectorAll('[data-prioridade]').length") == 4
    chrome.js("document.querySelector('[data-prioridade=analitico_prioritario]').click()")
    assert chrome.js("document.querySelector('#catalogo-resultados').innerText.includes('47 campos')")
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


def escolher_kowalska(chrome, campo, valor):
    chrome.js(f"""(() => {{
        const campo = document.querySelector('#kow-filtros').elements[{json.dumps(campo)}];
        campo.value = {json.dumps(valor)};
        campo.dispatchEvent(new Event('change', {{bubbles:true}}));
    }})()""")
    chrome.aguardar("!document.querySelector('#kow-resultados[aria-busy=true]')")


def validar_kowalska(chrome, base, dispositivo):
    navegar(chrome, base, "inicio", "local")
    chrome.js("document.querySelector('#visao a[href=\"#preferencias-kowalska\"]').click()")
    chrome.aguardar("!!document.querySelector('#kow-resultados .bar-chart') && !!document.querySelector('#kow-referencia summary')")
    assert chrome.js("document.querySelector('#navegacao [aria-current=page]').hash") == "#preferencias"
    assert chrome.js("document.querySelector('[data-fonte=kowalska]').getAttribute('aria-pressed')") == "true"
    assert chrome.js("document.querySelector('#kow-referencia').innerText.includes('Amostra polonesa')")
    res = abrir_json(base + "/kowalska/resumo")
    assert sum(len(metodos) for metodos in abrir_json(base + "/openapi.json", timeout=15)["paths"].values()) == 78
    amostras = {row["id"]: row["n"] for row in res["componentes"]}
    ref = chrome.js("document.querySelector('#kow-referencia').innerText")
    assert f'{amostras["questionario"]:,} consumidores'.replace(",", ".") in ref
    assert f'{amostras["sensorial"]} avaliadores' in ref
    assert chrome.js("document.querySelector('#kow-filtros [name=estado]').value") == "conferido"
    total = abrir_json(base + "/kowalska/frequencia-consumo?categoria=Every%20day")["dados"][-1]
    assert chrome.js("document.querySelector('#kow-resultados .bar-chart strong').innerText") == (
        str(total["pct_participantes"]).replace(".", ",") + "%")
    mulheres = abrir_json(base + "/kowalska/frequencia-consumo?sexo=Woman&categoria=Every%20day")["dados"][0]
    escolher_kowalska(chrome, "estrato", mulheres["base"]["estratos"][0]["id"])
    escolher_kowalska(chrome, "categoria", mulheres["categoria"]["id"])
    assert chrome.js("document.querySelector('#kow-resultados tbody').innerText.includes('45,8%')")
    assert chrome.js("document.querySelector('#kow-resultados tbody').innerText.includes('723 participantes')")
    escolher_kowalska(chrome, "tema", "qualidade-percebida")
    assert not chrome.js("document.querySelector('#kow-filtros [name=estrato]') !== null")
    chrome.js("document.querySelector('#kow-resultados details').open=true")
    assert chrome.js("document.querySelector('#kow-resultados table').innerText.includes('% de marcações')")
    q = abrir_json(base + "/kowalska/qualidade-percebida?categoria=Vitamins")["dados"][0]
    assert str(q["pct_marcacoes"]).replace(".", ",") + "%" in chrome.js(
        "document.querySelector('#kow-resultados tbody tr').innerText")
    assert chrome.js("parseFloat(document.querySelector('#kow-resultados .bar-track span').style.getPropertyValue('--width'))") == q["pct_participantes"]
    capturar(chrome, f"kowalska-qualidade-{dispositivo}")
    escolher_kowalska(chrome, "tema", "ingredientes-desejados")
    assert chrome.js("document.querySelector('#kow-resultados table') === null")
    escolher_kowalska(chrome, "estado", "aproximado")
    assert chrome.js("document.querySelector('#kow-resultados .bar-chart').innerText.includes('base indisponível') || "
                     "document.querySelector('#kow-resultados h3').innerText.includes('base indisponível')")
    assert chrome.js("document.querySelector('#kow-resultados tbody').textContent.includes('Indisponível')")
    escolher_kowalska(chrome, "tema", "interesse-inovacao")
    escolher_kowalska(chrome, "estado", "conflitante")
    assert chrome.js("document.querySelector('#kow-resultados tbody').innerText.includes('80,4%')")
    assert chrome.js("document.querySelector('#kow-resultados').innerText.includes('não foi medida')")
    escolher_kowalska(chrome, "tema", "avaliacao-sensorial")
    assert chrome.js("document.querySelector('#kow-resultados table').innerText.includes('4,4005')")
    assert chrome.js("document.querySelector('#kow-resultados table').innerText.includes('35 avaliadores')")
    escolher_kowalska(chrome, "tema", "criterios-escolha")
    assert chrome.js("document.querySelector('#kow-filtros [name=estrato]').parentElement.textContent.includes('Faixa etária')")
    assert chrome.js("document.querySelector('#kow-resultados tbody').innerText.includes('21 a 30')")
    escolher_kowalska(chrome, "estado", "conferido")
    status = {"ingredientes-desejados": "aproximado", "interesse-inovacao": "conflitante"}
    temas = chrome.js("[...document.querySelector('#kow-filtros [name=tema]').options].map(o=>o.value)")
    assert len(temas) == 15
    for tema in temas:
        escolher_kowalska(chrome, "tema", tema)
        escolher_kowalska(chrome, "estado", status.get(tema, "conferido"))
        response = abrir_json(f"{base}/kowalska/{tema}?estado_validacao={status.get(tema, 'conferido')}")
        assert chrome.js("document.querySelectorAll('#kow-resultados tbody tr').length") == response["total"], tema
        assert chrome.js("document.documentElement.scrollWidth <= innerWidth + 1"), tema
    chrome.js("document.querySelector('[data-fonte=freire]').click()")
    chrome.aguardar("document.querySelector('#preferencias-corpo .bar-chart') && !document.querySelector('#kow-filtros')")


def validar_fontes_inicio(chrome, base, local):
    assert chrome.js("document.querySelector('#fontes-inicio-titulo').textContent") == "Fontes de dados utilizadas"
    fontes = chrome.js("""Object.fromEntries([...document.querySelectorAll('.source-card')].map(card =>
        [card.dataset.source, {texto: card.innerText, link: card.querySelector('a').href}]))""")
    esperadas = {"pof", "freire", "kowalska", "fcq"}
    assert set(fontes) == (esperadas | {"amazon"} if local else esperadas)
    assert fontes["fcq"]["link"] == "https://doi.org/10.17632/4g5t95nnxf.2"
    assert fontes["pof"]["link"].startswith("https://www.ibge.gov.br/")
    assert fontes["freire"]["link"] == "https://doi.org/10.1016/j.foodres.2025.117874"
    assert fontes["kowalska"]["link"] == "https://doi.org/10.32383/appdr/196513"
    assert "consulta local" in fontes["kowalska"]["texto"]
    if not local:
        return
    visao = abrir_json(base + "/frente-c/visao-geral", timeout=15)
    secao = next(item for item in visao["secoes"] if item["fonte"] == "kowalska")
    destaques = chrome.js("""(() => {
        const secao = document.querySelector('#visao a[href="#preferencias-kowalska"]').closest('section');
        return [...secao.querySelectorAll('.metrics > .card strong')].map(item => item.innerText);
    })()""")
    assert destaques == [str(item["resultado"]).replace(".", ",") + "%" for item in secao["cartoes"]]
    catalogo = abrir_json(base + "/dicionario", timeout=15)
    chrome.aguardar("document.querySelector('#fcq-inventario-inicio')?.innerText.includes('168 campos documentados')")
    fontes["fcq"]["texto"] = chrome.js("document.querySelector('.source-card[data-source=fcq]').innerText")
    assert "525 participantes" in fontes["fcq"]["texto"]
    for fonte in esperadas:
        campos = catalogo["resumo"]["por_base"][fonte]
        tabelas = {row["tabela"]: row["total"] for row in catalogo["variaveis"] if row["base"] == fonte}
        assert f"{campos} campos documentados" in fontes[fonte]["texto"]
        fisicas = [nome for nome in tabelas if not nome.startswith("v_fcq_")]
        assert f"{len(fisicas)} tabelas" in fontes[fonte]["texto"]
        if fonte == "pof":
            assert f"{sum(tabelas.values()):,} linhas".replace(",", ".") in fontes[fonte]["texto"]
        elif fonte == "freire":
            assert f"{sum(tabelas.values())} registros" in fontes[fonte]["texto"]
    freire = abrir_json(base + "/freire/resumo")
    assert f'{freire["amostra_analitica"]} participantes' in fontes["freire"]["texto"]
    kowalska = abrir_json(base + "/kowalska/resumo")
    for componente, rotulo in zip(kowalska["componentes"], ("consumidores", "avaliadores")):
        assert f'{componente["n"]:,} {rotulo}'.replace(",", ".") in fontes["kowalska"]["texto"]
    assert f'{kowalska["resultados_agregados"]} resultados agregados' in fontes["kowalska"]["texto"]
    assert f'{kowalska["registros_auxiliares"]} registros auxiliares' in fontes["kowalska"]["texto"]


def selecionar_fcq(chrome, campo, valor):
    chrome.js(f"""(() => {{
        const el = document.querySelector('#fcq-filtros [name=' + {json.dumps(campo)} + ']');
        el.value = {json.dumps(valor)};
        el.dispatchEvent(new Event('change', {{bubbles: true}}));
    }})()""")
    chrome.aguardar("!document.querySelector('#fcq-painel[aria-busy=true]') && !document.querySelector('#fcq-painel .error')")


def validar_fcq(chrome, base, dispositivo):
    navegar(chrome, base, "comportamento", "local")
    chrome.js("document.querySelector('[data-comportamento-fonte=fcq]').click()")
    chrome.aguardar("document.querySelectorAll('#fcq-painel .bar-chart li').length === 8")
    ranking = abrir_json(base + "/fcq/ranking-dimensoes")["dados"]
    assert chrome.js("[...document.querySelectorAll('#fcq-painel .bar-chart strong')].map(el=>el.textContent)") == [
        f"{r['media']:.2f}".rstrip("0").rstrip(".").replace(".", ",") for r in ranking
    ]
    largura = chrome.js("parseFloat(document.querySelector('#fcq-painel .bar-track span').style.getPropertyValue('--width'))")
    assert abs(largura - (ranking[0]["media"] - 1) * 100 / 6) < .01
    assert chrome.js("document.querySelector('#fcq-painel .fcq-legenda-escala').textContent.trim()") == "17"
    assert chrome.js("document.querySelector('#navegacao [aria-current=page]').hash") == "#comportamento"
    capturar(chrome, f"fcq-ranking-{dispositivo}")
    selecionar_fcq(chrome, "tema", "escores")
    assert chrome.js("document.querySelector('#fcq-filtros [name=estrato]').parentElement.hidden")
    assert chrome.js("document.querySelector('#fcq-filtros [name=grupo]').parentElement.hidden")
    selecionar_fcq(chrome, "dimensao", "dep_4")
    assert chrome.js("document.querySelector('#fcq-painel tbody').innerText.includes('Apelo sensorial')")
    selecionar_fcq(chrome, "tema", "questionario")
    assert chrome.js("document.querySelectorAll('#fcq-painel tbody tr').length") == 36
    selecionar_fcq(chrome, "estado_validacao", "indisponivel")
    assert chrome.js("document.querySelectorAll('#fcq-painel tbody tr').length") == 6
    selecionar_fcq(chrome, "tema", "respostas")
    selecionar_fcq(chrome, "item", "fcq_17")
    dist = abrir_json(base + "/fcq/distribuicao-respostas?item=fcq_17")["dados"]
    assert chrome.js("document.querySelectorAll('#fcq-painel .bar-chart li').length") == len(dist)
    for valor in ("vínculo indisponível", "Base total: 525", "Válidas: 519", "Inválidas: 1", "Ausentes: 5"):
        assert valor in chrome.js("document.querySelector('#fcq-painel').innerText")
    selecionar_fcq(chrome, "tema", "estatisticas")
    selecionar_fcq(chrome, "escopo", "escore_depositado")
    assert chrome.js("document.querySelectorAll('#fcq-painel tbody tr').length") == 8
    selecionar_fcq(chrome, "tema", "cruzamentos")
    cruzamentos = abrir_json(base + "/fcq/cruzamentos?limite=20", timeout=10)
    assert cruzamentos["total"] == 756
    assert chrome.js("document.querySelector('#fcq-painel .pager').innerText.includes('756')")
    chrome.js("document.querySelector('#fcq-painel [data-fcq-offset=\"20\"]').click()")
    chrome.aguardar("document.querySelector('#fcq-painel .pager')?.innerText.includes('21–40')")
    selecionar_fcq(chrome, "estrato", "sexo")
    assert chrome.js("document.querySelector('#fcq-painel .pager').innerText.includes('36')")
    assert chrome.js("[...document.querySelector('#fcq-filtros [name=grupo]').options].map(o=>o.value)") == ["", "1"]
    selecionar_fcq(chrome, "grupo", "1")
    selecionar_fcq(chrome, "item", "fcq_29")
    assert chrome.js("document.querySelectorAll('#fcq-painel tbody tr').length") == 1
    assert chrome.js("document.querySelector('#fcq-painel tbody').innerText.includes('319')")
    for tema in ("perfil", "qualidade", "metodologia"):
        selecionar_fcq(chrome, "tema", tema)
        assert chrome.js("document.documentElement.scrollWidth <= innerWidth + 1")
    assert chrome.js("document.querySelector('#fcq-painel').innerText.includes('CC BY 4.0')")
    chrome.js("document.querySelector('[data-comportamento-fonte=freire]').click()")
    chrome.aguardar("document.querySelector('#comportamento-corpo').innerText.includes('Fig. 6F')")


def validar_amazon(chrome, base, dispositivo):
    navegar(chrome, base, "amazon", "local")
    chrome.aguardar("!!document.querySelector('#amazon-resultados .bar-chart')")
    assert chrome.js("document.querySelector('#amazon-corpo h2').innerText") == "Panorama da curadoria"
    assert chrome.js("document.querySelector('#amazon-corpo details:last-child summary').innerText") == "Processamento e revisão"
    total = abrir_json(base + "/amazon/produtos?agrupar=categoria", timeout=15)["total"]
    assert chrome.js("document.querySelectorAll('#amazon-resultados .bar-chart li').length") == total
    def selecionar(campo, valor):
        chrome.js(f"""(() => {{
            const el = document.querySelector('#amazon-filtros').elements[{json.dumps(campo)}];
            el.value = {json.dumps(valor)};
            if (el.value !== {json.dumps(valor)}) throw Error('Opção ausente');
            el.dispatchEvent(new Event('change', {{bubbles: true}}));
        }})()""")
        chrome.aguardar("!document.querySelector('#amazon-resultados[aria-busy=true]')")
        assert not chrome.js("!!document.querySelector('#amazon-resultados .error')")
        assert chrome.js("document.documentElement.scrollWidth <= innerWidth + 1")
    selecionar("estado", "direto")
    selecionar("categoria", "iogurte")
    assert chrome.js("document.querySelector('#amazon-resultados tbody').innerText.includes('Iogurte')")
    selecionar("area", "Características funcionais")
    selecionar("consulta", "Alegações comerciais")
    selecionar("area", "Avaliações dos consumidores")
    selecionar("categoria", "")
    selecionar("coorte", "nova_sem_rotulo_iogurte")
    assert chrome.js("document.querySelector('#amazon-resultados .muted').innerText.includes('Novas sem rótulo de iogurte')")
    assert chrome.js("document.querySelector('#amazon-resultados thead').innerText.includes('Duplicadas exatas')")
    selecionar("area", "Percepções sensoriais")
    selecionar("categoria", "pudim")
    selecionar("polaridade", "positiva")
    assert chrome.js("document.querySelector('#amazon-resultados tbody').innerText.includes('Positiva')")
    capturar(chrome, f"amazon-sensorial-{dispositivo}")
    selecionar("area", "Comportamento e experiências de consumo")
    selecionar("consulta", "Reclamações e problemas")
    assert chrome.js("!!document.querySelector('#amazon-resultados .bar-chart')")
    selecionar("area", "Qualidade dos dados e metodologia")
    assert chrome.js("document.querySelector('#amazon-resultados').innerText.includes('USD')")
    selecionar("consulta", "Métricas de validação")
    assert chrome.js("!!document.querySelector('#amazon-resultados table')")


def validar_amazon_sintetica(chrome, base):
    navegar(chrome, base, "amazon", "local")
    chrome.aguardar("!!document.querySelector('#amazon-resultados .bar-chart')")
    assert chrome.js("document.querySelectorAll('#amazon-resultados tbody tr').length") == 12
    assert chrome.js("document.querySelectorAll('#amazon-resultados .bar-chart li').length") == 117
    chrome.js("""document.querySelector('#amazon-resultados [data-amazon-offset="12"]').click()""")
    chrome.aguardar("document.querySelector('#amazon-resultados .pager')?.innerText.includes('13–24')")
    assert chrome.js("document.querySelectorAll('#amazon-resultados .bar-chart li').length") == 117
    chrome.js("""const f = document.querySelector('#amazon-filtros').elements;
        f.consulta.value='Marcas'; f.consulta.dispatchEvent(new Event('change', {bubbles:true}));""")
    chrome.aguardar("document.querySelector('#amazon-resultados tbody')?.innerText.includes('Marca fictícia')")
    assert not chrome.js("document.querySelector('#amazon-resultados tbody').innerText.includes('\"Marca fictícia\"')")


def main():
    if CAPTURAS:
        Path(CAPTURAS).mkdir(parents=True, exist_ok=True)
    local = os.environ.get("BIODESSERT_SITE_URL", "http://127.0.0.1:8008")
    with ExitStack() as stack:
        publico = servidor(stack, "publico")
        verificar_api_publica(publico)
        pasta_sintetica = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="amazon-sintetica-")))
        banco = pasta_sintetica / "teste.sqlite"
        banco_sintetico(banco)
        # Exercita o gráfico completo com mais de uma página da API, sem valores do piloto.
        with closing(sqlite3.connect(banco)) as db:
            db.executemany("INSERT INTO tipo_produto VALUES ('ZZ00000001',?,?)",
                           [(f"categoria fictícia {i}", i + 2) for i in range(114)])
            db.commit()
        amazon_sintetica = servidor(stack, "local", amazon_banco=banco)
        falha = servidor(stack, "local", pof_ausente=True)
        sem_kowalska = servidor(stack, "local", kowalska_ausente=True)
        sem_fcq = servidor(stack, "local", fcq_ausente=True)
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
                if pagina == "inicio":
                    validar_fontes_inicio(chrome, local, local=True)
                capturar(chrome, f"{i:02d}-{pagina}-{tipo}")
            validar_kowalska(chrome, local, tipo)
            validar_fcq(chrome, local, tipo)
            validar_amazon(chrome, local, tipo)
            for pagina in (p for p in PAGINAS if p != "oportunidades"):
                navegar(chrome, publico, pagina, "público")
                if pagina == "inicio":
                    validar_fontes_inicio(chrome, publico, local=False)
                assert chrome.js("[...document.querySelectorAll('[data-local]')].every(el=>el.hidden)")
                assert not chrome.js(f"document.querySelector('#{pagina} .error') !== null")
            chrome.js("document.querySelector('[data-tab=dicionario]').click()")
            chrome.aguardar("document.querySelector('#catalogo-resultados')?.innerText.includes('188 campos')")
            assert chrome.js("document.querySelector('#catalogo-filtros [name=base] option[value=pof]') === null")
            chrome.js("location.hash='amazon'")
            chrome.aguardar("!document.querySelector('#inicio').hidden")
            assert chrome.js("document.querySelector('#amazon') === null && !document.querySelector('[data-source=amazon]')")
            chrome.js("location.hash='preferencias-kowalska'")
            chrome.aguardar("!document.querySelector('#preferencias').hidden && !!document.querySelector('#preferencias-corpo .bar-chart')")
            assert chrome.js("document.querySelector('#preferencias-fontes').hidden && !document.querySelector('#kow-filtros')")
            chrome.js("location.hash='comportamento-fcq'")
            chrome.aguardar("!document.querySelector('#inicio').hidden && !!document.querySelector('#visao .card')")
            assert chrome.js("document.querySelector('#comportamento-fontes').hidden && !document.querySelector('#fcq-filtros')")
        chrome.chamar("Emulation.setDeviceMetricsOverride", width=320, height=900, deviceScaleFactor=1, mobile=True)
        validar_amazon(chrome, local, "celular-estreito")
        validar_amazon_sintetica(chrome, amazon_sintetica)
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
        navegar(chrome, sem_kowalska, "inicio", "local")
        assert chrome.js("document.querySelector('#visao').innerText.includes('Fonte indisponível neste momento')")
        assert chrome.js("document.querySelector('#visao').innerText.includes('Morango')")
        navegar(chrome, sem_kowalska, "preferencias", "local")
        chrome.js("document.querySelector('[data-fonte=kowalska]').click()")
        chrome.aguardar("!!document.querySelector('#kow-resultados [role=alert]')")
        chrome.js("document.querySelector('[data-fonte=freire]').click()")
        chrome.aguardar("!!document.querySelector('#preferencias-corpo .bar-chart')")
        navegar(chrome, sem_kowalska, "dados", "local")
        chrome.js("document.querySelector('[data-tab=dicionario]').click()")
        chrome.aguardar("document.querySelector('#catalogo-resultados')?.innerText.includes('754 campos')")
        navegar(chrome, sem_fcq, "inicio", "local")
        chrome.aguardar("document.querySelector('#fcq-inventario-inicio').innerText.includes('indisponível')")
        assert chrome.js("document.querySelector('#visao').innerText.includes('Morango')")
        navegar(chrome, sem_fcq, "comportamento", "local")
        chrome.js("document.querySelector('[data-comportamento-fonte=fcq]').click()")
        chrome.aguardar("!!document.querySelector('#fcq-painel [role=alert]')")
        chrome.js("document.querySelector('[data-comportamento-fonte=freire]').click()")
        chrome.aguardar("document.querySelector('#comportamento-corpo').innerText.includes('Fig. 6F')")
    print("Chrome: navegação, cinco fontes, rankings, filtros, catálogos, acesso público e falhas verificados em 1440, 390 e 320 px.")


if __name__ == "__main__":
    main()
