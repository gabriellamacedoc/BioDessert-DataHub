"""Monta uma distribuição local a partir das quatro candidatas preservadas."""
import argparse
import csv
import hashlib
import json
import shutil
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

ARQUIVO = "consolidado.db"
ESQUEMA = """
PRAGMA user_version=1;
CREATE TABLE ciencia (
    id INTEGER PRIMARY KEY, estudo INTEGER NOT NULL, autores TEXT, titulo TEXT, doi TEXT,
    etapa TEXT NOT NULL, produto TEXT, grupo TEXT, categoria TEXT NOT NULL,
    variavel TEXT NOT NULL, estatistica TEXT NOT NULL, valor REAL NOT NULL, unidade TEXT NOT NULL,
    escala TEXT, denominador INTEGER CHECK(denominador>0), fonte TEXT NOT NULL,
    localizador TEXT NOT NULL, nota TEXT
);
CREATE INDEX ciencia_filtro ON ciencia(estudo,unidade,id);
CREATE TABLE consumo (
    id INTEGER PRIMARY KEY, codigo_usda INTEGER NOT NULL UNIQUE, descricao TEXT NOT NULL,
    registros INTEGER NOT NULL CHECK(registros>0), pessoas INTEGER NOT NULL CHECK(pessoas>0),
    gramas_media_amostral REAL NOT NULL, fonte TEXT NOT NULL
);
CREATE TABLE catalogo (
    id INTEGER PRIMARY KEY, chave TEXT NOT NULL UNIQUE, produto TEXT NOT NULL, marca TEXT NOT NULL,
    categoria TEXT NOT NULL, massa_g INTEGER NOT NULL CHECK(massa_g>0), gtin TEXT UNIQUE,
    identificacao TEXT NOT NULL, fonte TEXT NOT NULL
);
CREATE TABLE mercado (
    id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE, produto TEXT NOT NULL, marca TEXT NOT NULL,
    gtin TEXT, massa_g INTEGER NOT NULL CHECK(massa_g>0), preco REAL NOT NULL CHECK(preco>0),
    moeda TEXT NOT NULL, tipo_preco TEXT NOT NULL, preco_regular REAL, brl_100g REAL NOT NULL,
    estabelecimento TEXT NOT NULL, canal TEXT NOT NULL, localizacao TEXT NOT NULL,
    data_hora TEXT NOT NULL, disponibilidade TEXT NOT NULL, fonte TEXT NOT NULL
);
CREATE TABLE avaliacoes (
    id INTEGER PRIMARY KEY, categoria TEXT NOT NULL UNIQUE, avaliacoes INTEGER NOT NULL,
    produtos INTEGER NOT NULL, sabor INTEGER NOT NULL, textura INTEGER NOT NULL,
    preco INTEGER NOT NULL, aceitacao INTEGER NOT NULL, fonte TEXT NOT NULL
);
"""
NOTAS = {
    "ciencia": "Transcrições com fonte primária, localizador e sem conflito. Denominadores ausentes permanecem nulos.",
    "consumo": "Recordatório NHANES dos Estados Unidos. Contagens por código e média descritiva da amostra. Uma pessoa pode aparecer em vários códigos.",
    "catalogo": "Produtos sem GTIN têm identificação provisória por fonte ou SKU.",
    "mercado": "Captura de varejo em 27/11/2026. Disponibilidade exibida no canal online, sem confirmação de estoque físico.",
    "avaliacoes": "Agregados de menções lexicais. Avaliações internacionais autoselecionadas, sem inferência de polaridade ou representatividade brasileira.",
}
BASES = {
    "consumo": "consumo_candidata_20261127",
    "mercado": "mercado_candidata_20261127",
    "avaliacoes": "amazon_candidata_20261127",
}


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verificar(pasta, hashes):
    for nome, valor in hashes.items():
        if sha256(pasta / nome) != valor:
            raise ValueError(f"Arquivo divergente: {nome}")


def abrir(p):
    return sqlite3.connect(f"{p.resolve().as_uri()}?mode=ro", uri=True)


def integridade(db):
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():
        raise ValueError("Falha de integridade SQLite")


def ler_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def agrupar(rows, chaves):
    grupos = defaultdict(list)
    for r in rows:
        grupos[chaves(r)].append(r)
    return grupos


def inserir(db, tabela, linhas, *, id_automatico=False):
    for i, linha in enumerate(linhas, 1):
        valores = (i, *linha) if id_automatico else linha
        db.execute(f"INSERT INTO {tabela} VALUES ({','.join('?' for _ in valores)})", valores)


def ciencia(destino, pasta, decisoes):
    origem = json.loads((pasta / "manifesto.json").read_text())
    verificar(pasta, origem["arquivos_sha256"])
    encerramento = {int(r["id"]): r for r in ler_csv(decisoes)} if decisoes else {}
    with closing(abrir(pasta / "evidencias_cientificas_v5_candidata.db")) as db:
        integridade(db)
        linhas = db.execute("""
            SELECT r.id,r.estudo,e.autores,e.titulo,e.doi,r.etapa,r.produto,r.grupo,r.categoria,
                   r.variavel,r.estatistica,r.valor,r.unidade,r.escala,r.denominador,
                   v.fonte_externa,v.localizador,v.nota,v.situacao,r.status
            FROM resultados_agregados r JOIN estudos_cientificos e ON r.estudo=e.id
            JOIN verificacao_externa v ON v.resultado=r.id ORDER BY r.id
        """).fetchall()
        if len(linhas) != db.execute("SELECT count(*) FROM resultados_agregados").fetchone()[0]:
            raise ValueError("Trilha científica incompleta")
    resumo = Counter()
    for *dados, estado, status in linhas:
        revisao = encerramento.pop(dados[0], None)
        if revisao and revisao["situacao_original"] != estado:
            raise ValueError(f"Situação científica divergente: {dados[0]}")
        if revisao and revisao["decisao"] == "confirmado":
            if estado != "pendente" or float(revisao["valor"]) != dados[11]:
                raise ValueError(f"Confirmação incompatível: {dados[0]}")
            dados[-3:] = (revisao["fonte"], revisao["localizador"], revisao["motivo"])
            estado = "transcricao conferida"
        if estado != "transcricao conferida" or status == "conflitante":
            if not revisao or revisao["decisao"] not in {"excluido", "ressalva mantida"}:
                raise ValueError(f"Resultado sem decisão de fechamento: {dados[0]}")
            resumo["com_ressalva" if estado == "transcricao com ressalva" else "excluidos_sem_confirmacao"] += 1
            continue
        if not dados[-3] or not dados[-2]:
            raise ValueError(f"Resultado científico sem evidência: {dados[0]}")
        inserir(destino, "ciencia", [dados])
        resumo["conferidos"] += 1
    if encerramento:
        raise ValueError("Decisão sobre resultado inexistente")
    return dict(resumo)


def consumo(db, pasta):
    meta = json.loads((pasta / "nhanes_metadados.json").read_text())
    rows = ler_csv(pasta / "nhanes_recall_d1_recorte.csv")
    pessoas = {r["SEQN"] for r in rows}
    if len(rows) != len({(r["SEQN"], r["DR1ILINE"]) for r in rows}) or (len(rows), len(pessoas)) != (
        meta["linhas_extraidas"], meta["pessoas_no_recorte"]
    ):
        raise ValueError("Unicidade ou cobertura NHANES divergente")
    grupos = agrupar(rows, lambda r: (int(r["codigo_usda"]), r["descricao_usda"]))
    for (codigo, descricao), grupo in sorted(grupos.items()):
        gramas = [float(r["DR1IGRMS"]) for r in grupo]
        if not all(v > 0 for v in gramas) or not all(r["DR1DRSTZ"] == "1.0" and float(r["WTDRD1"]) > 0 for r in grupo):
            raise ValueError("Recordatório inválido")
        inserir(db, "consumo", [(codigo, codigo, descricao, len(grupo), len({r["SEQN"] for r in grupo}),
                                 sum(gramas) / len(gramas), meta["fonte"])])
    return {"registros_individuais_validados": len(rows), "pessoas": len(pessoas), "agregados_expostos": len(grupos)}


def gtin_valido(gtin):
    return len(gtin) in (8, 12, 13, 14) and gtin.isascii() and gtin.isdigit() and sum(
        int(v) * (3 if i % 2 else 1) for i, v in enumerate(reversed(gtin))
    ) % 10 == 0


def mercado(db, pasta):
    catalogo = ler_csv(pasta / "catalogo_piloto.csv")
    descartes = ler_csv(pasta / "catalogo_descartes.csv")
    if any(r["gtin"] and not gtin_valido(r["gtin"]) for r in catalogo):
        raise ValueError("GTIN inválido")
    inserir(db, "catalogo", [
        (r["id_fonte"], r["produto"], r["marca"], r["categoria"], int(r["massa_g"]),
         r["gtin"] or None, r["identificacao"], r["url"]) for r in catalogo
    ], id_automatico=True)
    linhas = ler_csv(pasta / "mercado_recife.csv")
    aceitas = []
    for r in linhas:
        if r["ressalva"] or not r["quantidade"]:
            continue
        preco, massa = Decimal(r["preco"]), int(r["quantidade"])
        if r["moeda"] != "BRL" or r["unidade"] != "g" or round(preco * 100 / massa, 2) != Decimal(r["brl_100g"]):
            raise ValueError("Preço por unidade inconsistente")
        aceitas.append((r["sku"], r["produto"], r["marca_fonte"], r["gtin"] or None, massa, float(preco),
                        r["moeda"], r["tipo_preco"], float(r["preco_regular_quando_promocao"]) if r["preco_regular_quando_promocao"] else None,
                        float(r["brl_100g"]), r["estabelecimento"], r["canal"], r["localizacao"], r["data_hora"],
                        r["disponibilidade_exibida"], r["url_produto"]))
    inserir(db, "mercado", aceitas, id_automatico=True)
    return ({"registros": len(catalogo), "com_gtin": sum(bool(r["gtin"]) for r in catalogo),
             "descartes_anteriores": len(descartes)},
            {"registros": len(aceitas), "excluidos_identidade_ou_embalagem": len(linhas) - len(aceitas)})


def avaliacoes(db, pasta):
    meta = json.loads((pasta / "amazon_metadados.json").read_text())
    rows = ler_csv(pasta / "amazon_avaliacoes_piloto.csv")
    produtos = {r["parent_asin"]: r["categoria"] for r in ler_csv(pasta / "amazon_produtos_piloto.csv")}
    if len(rows) != len({r["id_extracao"] for r in rows}) or len(rows) != meta["avaliacoes_extraidas"]:
        raise ValueError("Unicidade ou cobertura de avaliações divergente")
    temas = ("sabor", "textura", "preço", "aceitação")
    for tema in temas:
        if sum(bool(r[tema]) for r in rows) != meta["mencoes_por_tema"][tema]:
            raise ValueError(f"Contagem de menções divergente: {tema}")
    grupos = agrupar(rows, lambda r: produtos[r["parent_asin"]])
    inserir(db, "avaliacoes", [
        (cat, len(grupo), len({r["parent_asin"] for r in grupo}),
         *(sum(bool(r[t]) for r in grupo) for t in temas), meta["fonte"])
        for cat, grupo in sorted(grupos.items())
    ], id_automatico=True)
    return {"registros_validados": len(rows), "produtos": len({r["parent_asin"] for r in rows}),
            "agregados_expostos": len(grupos), "duplicatas_encontradas": meta["duplicatas"]}


def montar(destino, cientifica=None, coletas=None, decisoes=None):
    if destino.exists():
        raise FileExistsError(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destino.parent) as temp:
        pacote = Path(temp) / "pacote"
        pacote.mkdir(mode=0o700)
        banco = pacote / ARQUIVO
        referencias = {}
        with closing(sqlite3.connect(banco)) as db, db:
            db.executescript(ESQUEMA)
            contagens = {}
            if cientifica:
                dirs = {k: coletas / nome for k, nome in BASES.items()}
                for k, dir_ in dirs.items():
                    hashes = dict(reversed(linha.split(maxsplit=1)) for linha in (dir_ / "SHA256SUMS").read_text().splitlines())
                    verificar(dir_, hashes)
                    referencias[k] = hashes
                contagens["ciencia"] = ciencia(db, cientifica, decisoes)
                contagens["consumo"] = consumo(db, dirs["consumo"])
                contagens["catalogo"], contagens["mercado"] = mercado(db, dirs["mercado"])
                contagens["avaliacoes"] = avaliacoes(db, dirs["avaliacoes"])
                referencias["ciencia"] = sha256(cientifica / "manifesto.json")
                referencias["encerramento"] = sha256(decisoes)
            integridade(db)
        banco.chmod(0o600)
        manifesto = {
            "versao": "2026.11.27" if cientifica else "Demonstração vazia",
            "estado": "estavel" if cientifica else "demonstracao",
            "esquema": 1, "sha256": sha256(banco), "contagens": contagens, "notas": NOTAS,
            "referencias_sha256": referencias,
        }
        (pacote / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n")
        if decisoes:
            shutil.copyfile(decisoes, pacote / "decisoes_cientificas.csv")
        pacote.rename(destino)
    return manifesto


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    parser.add_argument("--ciencia", type=Path)
    parser.add_argument("--coletas", type=Path)
    parser.add_argument("--decisoes", type=Path)
    args = parser.parse_args()
    if any((args.ciencia, args.coletas, args.decisoes)) and not all((args.ciencia, args.coletas, args.decisoes)):
        parser.error("Informe ciência, coletas e decisões juntos para a versão estável")
    print(json.dumps(montar(args.destino, args.ciencia, args.coletas, args.decisoes), ensure_ascii=False, indent=2))
