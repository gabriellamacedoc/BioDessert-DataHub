import unittest
from html.parser import HTMLParser

from app.main import criar_app
from test_api import requisitar


class PainelHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paginas = []
        self.privados = []
        self.assets = []

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == "section" and props.get("class") == "page":
            self.paginas.append(props["id"])
        if "data-local" in props:
            self.privados.append(props)
        for chave in ("src", "href"):
            if props.get(chave, "").startswith("/static/"):
                self.assets.append(props[chave].split("?")[0])


class TesteDashboard(unittest.TestCase):
    def test_shell_seis_paginas_e_controles_locais_fechados_por_padrao(self):
        for modo in ("local", "publico"):
            app = criar_app(modo)
            status, html = requisitar("/", raw=True, aplicacao=app)
            self.assertEqual(status, 200)
            parser = PainelHTML()
            parser.feed(html.decode())
            self.assertEqual(parser.paginas, [
                "inicio", "mercado", "preferencias", "comportamento", "oportunidades", "dados",
            ])
            self.assertTrue(parser.privados)
            self.assertTrue(all("hidden" in props for props in parser.privados))
            self.assertEqual(set(parser.assets), {"/static/style.css", "/static/site.js"})
            for path in parser.assets:
                self.assertEqual(requisitar(path, raw=True, aplicacao=app)[0], 200)

    def test_nenhuma_captura_ou_banco_e_servido_como_arquivo(self):
        app = criar_app("publico")
        for path in ("/data/previa-etapa5/01-inicio-desktop.png", "/static/01-inicio-desktop.png",
                     "/data/evidencias_cientificas.db", "/data/dicionario_unificado.csv"):
            self.assertEqual(requisitar(path, raw=True, aplicacao=app)[0], 404)
