import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ETAPAS = (
    "tratar_base_v2",
    "validar_base_v2",
    "enriquecer_base_v2",
    "consolidar_base_v2",
)


def main():
    parser = argparse.ArgumentParser(description="Reproduz a base v2 em um diretório novo.")
    parser.add_argument("--bruto", type=Path, default=RAIZ / "data/raw/base_ampliada_v2.json")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    saida = args.saida.resolve()
    if saida.exists():
        parser.error("--saida deve apontar para um diretório novo.")

    with tempfile.TemporaryDirectory(prefix="biodessert-v2-") as temporario:
        raiz = Path(temporario)
        dados = raiz / "data"
        (dados / "raw").mkdir(parents=True)
        (dados / "processed").mkdir()
        shutil.copyfile(args.bruto, dados / "raw/base_ampliada_v2.json")
        for etapa in ETAPAS:
            comando = [sys.executable, str(RAIZ / "scripts" / f"{etapa}.py")]
            if etapa == "tratar_base_v2":
                comando.extend(("--raiz", str(raiz)))
            subprocess.run(comando, cwd=raiz, check=True)
        shutil.copytree(dados / "processed", saida)
    print(f"Arquivos processados em {saida}")


if __name__ == "__main__":
    main()
