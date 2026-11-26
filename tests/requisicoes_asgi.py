from urllib.parse import urlencode

from app.main import app


async def requisitar(caminho, **parametros):
    mensagens = []

    async def receber():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def enviar(mensagem):
        mensagens.append(mensagem)

    await app(
        {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.4"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": caminho,
            "query_string": urlencode(parametros).encode(),
            "headers": [],
            "server": ("testserver", 80),
        },
        receber,
        enviar,
    )
    return mensagens[0]["status"], b"".join(
        mensagem.get("body", b"") for mensagem in mensagens[1:]
    )
