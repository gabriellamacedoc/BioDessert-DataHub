"""Obtém somente os originais da revisão registrada, sem sobrescrever cópias locais."""
import hashlib
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DESTINO = ROOT / "data/pof_2024_2025/originais"


def verificar(arquivo, entrada):
    with arquivo.open("rb") as fluxo:
        sha256 = hashlib.file_digest(fluxo, "sha256").hexdigest()
    if arquivo.stat().st_size != entrada["bytes"] or sha256 != entrada["sha256"]:
        raise ValueError(f"{entrada['arquivo']}: arquivo divergente da revisão homologada.")


def main():
    manifesto = json.loads((ROOT / "recursos/pof/originais.json").read_text())
    DESTINO.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DESTINO) as pasta:
        for entrada in manifesto:
            arquivo = DESTINO / entrada["arquivo"]
            if not arquivo.exists():
                temporario = Path(pasta) / arquivo.name
                subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                                "--proto", "=https", "--retry", "2", "--output",
                                str(temporario), entrada["url"]], check=True)
                verificar(temporario, entrada)
                temporario.rename(arquivo)
            verificar(arquivo, entrada)
            print(f"{arquivo.name}: verificado")


if __name__ == "__main__":
    main()
