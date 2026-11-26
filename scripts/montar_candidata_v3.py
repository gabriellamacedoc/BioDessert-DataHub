import argparse
import csv
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

from app.database import BANCO_PADRAO, RAIZ
from app.models.produto import Produto
from app.services.estatisticas import painel_estatistico
from app.services.evidencias import BANCO as BANCO_CIENTIFICO
from app.services.filtros import normalizar_texto
from scripts.coletar_v3 import TERMOS
from scripts.curar_base_v21 import gravar_csv, gravar_json, gravar_xlsx, tipar
from scripts.migrar_banco_v2 import CAMPOS, importar
from scripts.snapshots import calcular_sha256

REFERENCIA = BANCO_PADRAO.with_name("base_curada_v2_1.csv")
SAIDA = RAIZ / "data/processed/candidata_v3_0"


def ler_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        if set(leitor.fieldnames or []) != set(CAMPOS):
            raise ValueError(f"Campos inesperados em {path.name}")
        return list(leitor.fieldnames), list(leitor)


def avaliar_novo(linha):
    motivos = []
    if not linha["nome"].strip():
        motivos.append("sem nome")
    if float(linha["completude"] or 0) < 50:
        motivos.append("completude abaixo de 50%")
    if linha["relevancia_pesquisa"] not in ("Escopo principal", "Escopo complementar"):
        motivos.append(linha["relevancia_pesquisa"])
    return motivos


SABORES_ADICIONAIS = {
    "Morango": "morango", "Frutas vermelhas": "frutas_vermelhas", "Baunilha": "baunilha",
    "Natural": "natural", "Maracuja": "maracuja", "Coco": "coco", "Abacaxi": "abacaxi",
    "Pistache": "pistache", "Amora": "amora", "Mel": "mel",
}


def completar_sabores(linha, bruto):
    texto = normalizar_texto(" ".join(
        str(bruto.get(campo) or "") for campo in (
            "product_name", "product_name_pt", "product_name_en", "product_name_es", "flavors",
        )
    )).replace("-", " ")
    sabores = {s.strip() for s in linha["sabores_padronizados"].split(",") if s.strip()}
    sabores.update(nome for nome, chave in SABORES_ADICIONAIS.items() if re.search(TERMOS[chave], texto))
    return ", ".join(sorted(sabores))


def incorporar(base, tratados, brutos):
    codigos = {linha["codigo_barras"] for linha in base}
    aceitos = [{**linha, "versao_base": "3.0 candidata"} for linha in base]
    triagem = []
    for linha in tratados:
        codigo = linha["codigo_barras"]
        if codigo in codigos:
            continue
        motivos = avaliar_novo(linha)
        triagem.append({
            "codigo_barras": codigo, "nome": linha["nome"], "categoria_final": linha["categoria_final"],
            "relevancia": linha["relevancia_pesquisa"], "completude": linha["completude"],
            "aceito": not motivos, "motivos": "; ".join(motivos),
            "prioridades_na_triagem": ", ".join(brutos[codigo].get("prioridades_v3", [])),
        })
        if not motivos:
            bruto = brutos[codigo]
            aceitos.append({
                **linha, "versao_base": "3.0 candidata",
                "data_extracao": bruto.get("data_extracao_v3") or linha["data_extracao"],
                "sabores_padronizados": completar_sabores(linha, bruto),
            })
        codigos.add(codigo)
    return aceitos, triagem


def tem_termo(texto, termo):
    return any(normalizar_texto(parte) == termo for parte in (texto or "").split(","))


def relatorio(linhas):
    produtos = [Produto(id=i, **tipar(linha)) for i, linha in enumerate(linhas, 1)]
    painel = painel_estatistico(produtos)
    escopo = [p for p in produtos if p.relevancia_pesquisa == "Escopo principal"]
    sabores = {nome: sum(tem_termo(p.sabores_padronizados, nome) for p in escopo)
               for nome in ("frutas vermelhas", "morango", "pistache")}
    cobertura = {
        "escopo_principal": len(escopo),
        "sabores": sabores,
        "produtos_com_sabores_identificados": sum(bool(p.sabores_padronizados) for p in escopo),
        "alegacao_probiotica_identificada": sum(
            normalizar_texto(p.alegacao_probiotica) == "mencao identificada" for p in escopo
        ),
        "microrganismos_identificados": sum(bool(p.microrganismos_identificados) for p in escopo),
        "potenciais_prebioticos_identificados": sum(bool(p.ingredientes_potencial_prebiotico) for p in escopo),
        "mencao_sem_adicao_de_acucar": sum(
            normalizar_texto(p.sem_adicao_acucar) == "mencao identificada" for p in escopo
        ),
        "cremosidade_mencionada": sum("cremos" in (normalizar_texto(p.textura_mencionada) or "") for p in escopo),
        "sobremesas_lacteas": sum(p.categoria_final == "Sobremesa lactea" for p in escopo),
        "sobremesas_lacteas_com_indicio_funcional": sum(
            p.categoria_final == "Sobremesa lactea" and bool(
                p.microrganismos_identificados or p.ingredientes_potencial_prebiotico
                or normalizar_texto(p.alegacao_probiotica) == "mencao identificada"
            ) for p in escopo
        ),
    }
    return {
        "total_produtos": len(produtos),
        "duplicidades": len(produtos) - len({p.codigo_barras for p in produtos}),
        "marcas_distintas": len(painel["ranking-marcas"]["itens"]),
        "completude": painel["completude-detalhada"]["registros"],
        "nutricionais_ausentes": {k: v["ausentes"] for k, v in painel["nutricao"].items()},
        "inconsistencias": painel["inconsistencias"]["valores_sinalizados"],
        "relevancia": painel["relevancia"],
        "categorias": painel["categorias"],
        "sabores": painel["sabores"],
        "microrganismos": painel["microrganismos"],
        "prebioticos": painel["prebioticos"],
        "cobertura_cientifica": cobertura,
    }, painel


def criar_banco(csv_candidato, destino):
    uri = f"{BANCO_PADRAO.as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as original, closing(sqlite3.connect(destino)) as copia:
        ids = dict(original.execute("SELECT codigo_barras, id FROM produtos"))
        original.backup(copia)
    importar(csv_candidato, destino)
    with closing(sqlite3.connect(f"{destino.as_uri()}?mode=ro", uri=True)) as db:
        ids_copia = dict(db.execute("SELECT codigo_barras, id FROM produtos"))
        if not all(ids_copia.get(codigo) == id_produto for codigo, id_produto in ids.items()):
            raise ValueError("O banco candidato alterou IDs de origem.")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Banco candidato sem integridade.")


def montar(snapshot, saida):
    if saida.exists():
        raise FileExistsError(f"Escolha uma nova saída: {saida}")
    manifesto_bruto = json.loads(snapshot.with_name("manifesto.json").read_text())
    if calcular_sha256(snapshot) != manifesto_bruto["sha256"]:
        raise ValueError("Checksum do snapshot diverge do manifesto.")
    dados = json.loads(snapshot.read_text())
    base_campos, base = ler_csv(REFERENCIA)
    brutos = {p["code"]: p for p in dados["produtos"]}
    if len(brutos) != len(dados["produtos"]) or not {p["codigo_barras"] for p in base} <= brutos.keys():
        raise ValueError("Snapshot com duplicidades ou sem cobertura da referência.")
    referencias = {path: calcular_sha256(path) for path in (BANCO_PADRAO, BANCO_CIENTIFICO, REFERENCIA)}
    saida.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=saida.parent, prefix=".candidata-") as pasta:
        raiz = Path(pasta)
        tratados = raiz / "tratados"
        subprocess.run(
            [sys.executable, "-B", "-m", "scripts.processar_base_v2", "--bruto", str(snapshot),
             "--saida", str(tratados)], cwd=RAIZ, check=True, stdout=subprocess.DEVNULL,
        )
        _, linhas = ler_csv(tratados / "base_consolidada_v2.csv")
        candidatos, triagem = incorporar(base, linhas, brutos)
        antes, _ = relatorio(base)
        depois, painel = relatorio(candidatos)
        pacote = raiz / "pacote"
        pacote.mkdir()
        csv_candidato = pacote / "base_candidata_v3_0.csv"
        gravar_csv(csv_candidato, base_campos, candidatos)
        tipados = [tipar(linha) for linha in candidatos]
        gravar_json(pacote / "base_candidata_v3_0.json", tipados)
        gravar_xlsx(pacote / "base_candidata_v3_0.xlsx", base_campos, tipados)
        gravar_csv(pacote / "triagem.csv", (
            "codigo_barras", "nome", "categoria_final", "relevancia", "completude",
            "aceito", "motivos", "prioridades_na_triagem",
        ), triagem)
        gravar_csv(pacote / "inconsistencias.csv", ("codigo_barras", "campo", "valor_original"), [
            {chave: valor for chave, valor in item.items() if chave != "id"}
            for item in painel["inconsistencias"]["itens"]
        ])
        gravar_csv(pacote / "qualidade.csv", ("campo", "preenchidos", "ausentes", "percentual"), [
            {"campo": campo, **dados_campo}
            for campo, dados_campo in painel["completude-detalhada"]["campos"].items()
        ])
        criar_banco(csv_candidato, pacote / "biodessert_v3_0_candidata.db")
        if any(calcular_sha256(path) != checksum for path, checksum in referencias.items()):
            raise ValueError("Uma referência mudou durante a montagem.")
        gravar_json(pacote / "comparacao.json", {
            "v2_1": antes, "candidata": depois, "novos_aceitos": len(candidatos) - len(base),
            "novos_no_snapshot": len(brutos) - len(base),
            "novos_rejeitados": sum(not l["aceito"] for l in triagem),
            "consultas": dict(Counter(c["situacao"] for c in dados["consultas"])),
            "nota": "Menções de rótulo e cobertura do catálogo não comprovam benefício, ausência ou demanda comercial.",
        })
        arquivos = {p.name: calcular_sha256(p) for p in sorted(pacote.iterdir()) if p.is_file()}
        gravar_json(pacote / "manifesto.json", {
            "versao": "3.0 candidata", "fonte": manifesto_bruto["fonte"], "licenca": "ODbL",
            "snapshot": {"caminho": str(snapshot.relative_to(RAIZ)) if snapshot.is_relative_to(RAIZ) else str(snapshot),
                         "sha256": manifesto_bruto["sha256"]},
            "referencias_sha256": {p.name: v for p, v in referencias.items()},
            "criterio_de_triagem": "Nome, completude mínima de 50% e escopo principal ou complementar.",
            "meta": 500, "meta_alcancada": len(candidatos) >= 500, "arquivos_sha256": arquivos,
            "ativada": False,
        })
        pacote.rename(saida)
    print(f"{len(candidatos)} produtos na candidata. Exportações em {saida}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Monta e avalia a versão candidata sem ativá-la.")
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--saida", default=SAIDA, type=Path)
    args = parser.parse_args()
    montar(args.snapshot.resolve(), args.saida.resolve())
