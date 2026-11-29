"""Executa a regressão autocontida ou histórica em uma cópia temporária."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ = Path(__file__).resolve().parents[1]
INSUMOS = (
    "data/biodessert.db",
    "data/evidencias_cientificas.db",
    "data/processed/curada_v2_1/biodessert_v2_1.db",
    "data/raw/base_ampliada_v2.json",
    "data/processed/base_consolidada_v2.csv",
    "data/processed/base_tratada_v2.csv",
    "data/processed/base_validada_v2.csv",
    "data/processed/base_enriquecida_v2.csv",
    "scripts/evidencias_v2/extracoes.py",
    "scripts/evidencias_v2/mapa_pof.csv",
    "scripts/evidencias_v3/extracoes.py",
    "scripts/evidencias_v4/estudos.py",
    "scripts/evidencias_v4/mercado.py",
    "scripts/evidencias_v4/ofertas.csv",
)
PACOTES = {
    "v2": "evidencias_cientificas_v2_candidata.db",
    "v3": "evidencias_cientificas_v3_candidata.db",
}


def copiar_insumo(origem, destino, nome):
    fonte = origem / nome
    if not fonte.resolve().is_relative_to(origem) or not fonte.is_file():
        raise ValueError(f"Insumo ausente ou fora da raiz autorizada: {nome}")
    alvo = destino / nome
    alvo.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(fonte, alvo)


def preparar_historico(origem, destino):
    for nome in INSUMOS:
        copiar_insumo(origem, destino, nome)
    for versao, banco in PACOTES.items():
        pacote = Path("data/processed/evidencias") / f"{versao}_candidata"
        manifesto = pacote / "manifesto.json"
        copiar_insumo(origem, destino, manifesto)
        arquivos = json.loads((destino / manifesto).read_text(encoding="utf-8"))["arquivos_sha256"]
        if banco not in arquivos:
            raise ValueError(f"Banco ausente do manifesto: {manifesto}")
        for nome in arquivos:
            relativo = Path(nome)
            if relativo.is_absolute() or ".." in relativo.parts:
                raise ValueError(f"Caminho inválido no manifesto: {nome}")
            copiar_insumo(origem, destino, pacote / relativo)


class Resultado(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.aprovados = 0

    def addSuccess(self, test):
        super().addSuccess(test)
        self.aprovados += 1


def resumo(aprovados=0, reprovados=0, pulados=0, erros=0, preparacao=0):
    print(f"Aprovados={aprovados} Reprovados={reprovados} Pulados={pulados} "
          f"Erros={erros} Erros de preparação={preparacao}", flush=True)


def executar(modo):
    loader = unittest.TestLoader()
    pasta = "tests" if modo == "historico" else "tests_autocontidos"
    suite = loader.discover(pasta)
    planejados = suite.countTestCases()
    resultado = unittest.TextTestRunner(verbosity=2, resultclass=Resultado).run(suite)
    preparacao = sum(
        teste.id().startswith(("setUpClass", "setUpModule", "unittest.loader._FailedTest"))
        for teste, _ in resultado.errors
    )
    resumo(resultado.aprovados, len(resultado.failures), len(resultado.skipped),
           len(resultado.errors) - preparacao, preparacao)
    if modo == "historico" and (planejados != 64 or resultado.aprovados != 64):
        print(f"Regressão histórica incompleta: {planejados} casos descobertos; esperados 64.")
        return 1
    return int(not resultado.wasSuccessful() or bool(resultado.skipped) or not planejados)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", choices=("autocontido", "historico"))
    parser.add_argument("--insumos", type=Path, help="Raiz autorizada com os caminhos relativos documentados")
    args = parser.parse_args()
    if (args.modo == "historico") != (args.insumos is not None):
        parser.error("Forneça --insumos somente para o modo historico.")

    ambiente = {
        chave: valor for chave, valor in os.environ.items()
        if not chave.startswith("BIODESSERT_") and chave not in {"PYTHONPATH", "PYTHONHOME"}
    }
    ambiente["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(prefix="biodessert-regressao-") as pasta:
        destino = Path(pasta)
        try:
            for nome in ("app", "docs", "scripts", "tests", "tests_autocontidos"):
                shutil.copytree(RAIZ / nome, destino / nome,
                                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.DS_Store"))
            if args.insumos:
                preparar_historico(args.insumos.resolve(), destino)
            else:
                ambiente.update(
                    BIODESSERT_DB_PATH=str(destino / "sintetico/produtos.db"),
                    BIODESSERT_EVIDENCIAS_DB_PATH=str(destino / "sintetico/evidencias.db"),
                    BIODESSERT_RELEASE_PATH=str(destino / "sintetico/consolidado"),
                )
        except (OSError, ValueError, KeyError) as erro:
            print(f"Falha na preparação: {erro}", file=sys.stderr)
            resumo(preparacao=1)
            return 1
        comando = (
            "from scripts.regressao import executar; "
            f"raise SystemExit(executar({args.modo!r}))"
        )
        return subprocess.run([sys.executable, "-B", "-c", comando],
                              cwd=destino, env=ambiente, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
