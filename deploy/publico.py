"""Inicia a distribuição pública com a cópia científica fornecida em runtime."""

import base64
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    origem = Path(os.environ.get("BIODESSERT_FREIRE_SECRET", "/etc/secrets/freire-publico.b64"))
    dados = base64.b64decode(origem.read_bytes().strip(), validate=True)
    if hashlib.sha256(dados).hexdigest() != os.environ.get("BIODESSERT_FREIRE_SHA256"):
        raise SystemExit("SHA-256 do pacote científico não confere.")
    with TemporaryDirectory(prefix="biodessert-publico-") as pasta:
        banco = Path(pasta) / "freire.sqlite3"
        banco.write_bytes(dados)
        banco.chmod(0o400)
        os.environ["BIODESSERT_EVIDENCIAS_DB_PATH"] = str(banco)
        os.environ["BIODESSERT_MODO"] = "publico"
        os.environ.pop("BIODESSERT_POF_PUBLICA_PATH", None)

        import uvicorn
        from app.main import app
        from app.services.evidencias import ler_evidencias

        if sum(map(len, ler_evidencias().values())) != 84:
            raise SystemExit("O pacote científico deve conter os 84 registros agregados homologados.")
        uvicorn.run(app, host=os.environ.get("BIODESSERT_HOST", "0.0.0.0"),
                    port=int(os.environ.get("PORT", "8008")))


if __name__ == "__main__":
    main()
