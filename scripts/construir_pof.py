"""Constrói e valida a base local a partir da revisão oficial diagnosticada."""
import csv
import hashlib
import json
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from pof_publica import gerar

ROOT = Path(__file__).resolve().parents[1] / "data/pof_2024_2025"
NUCLEO = {
    "Iogurtes (inclui petit suisse conforme cadastro)", "Leites fermentados",
    "Bebidas lácteas", "Coalhadas", "Cremes de leite e natas", "Doce de leite",
}
SCHEMA = Path(__file__).with_name("pof.sql")
MODULOS = ("CADERNETA_COLETIVA", "DESPESA_INDIVIDUAL")
UC = ("COD_UPA", "NUM_DOM", "NUM_UC")
FATOS = ("aquisicoes", "classificacao_incerta")


def carregar_json(nome):
    return json.loads((ROOT / nome).read_text())


def verificar_originais():
    for arquivo in carregar_json("manifesto.json"):
        with (ROOT / "originais" / arquivo["arquivo"]).open("rb") as entrada:
            if hashlib.file_digest(entrada, "sha256").hexdigest() != arquivo["sha256"]:
                raise ValueError(f"SHA-256 divergente em {arquivo['arquivo']}")


def registros(zip_ibge, tabela, campos, selecionar=None):
    layout = tabela["variaveis"]
    slices = {v["codigo"]: slice(v["inicio"] - 1, v["inicio"] - 1 + v["largura"])
              for v in layout if v["codigo"] in campos}
    tamanho = tabela["largura_dicionario"]
    with zip_ibge.open(tabela["arquivo"]) as entrada:
        for linha in entrada:
            if len(linha.rstrip(b"\r\n")) != tamanho:
                raise ValueError(f"Largura inválida em {tabela['arquivo']}")
            if selecionar is not None and linha[slices["V9001"]].strip() not in selecionar:
                continue
            yield {k: linha[campo].strip().decode() or None for k, campo in slices.items()}


def moeda(valor):
    return None if valor is None or Decimal(valor) == Decimal("9999999.99") else int(Decimal(valor) * 100)


def inserir(db, tabela, valores):
    db.execute(f"INSERT INTO {tabela} VALUES ({','.join('?' for _ in valores)})", valores)


def chave(r, campos):
    return tuple(r[campo] for campo in campos)


def moradores(db, zip_ibge, inventario):
    campos = (*UC, "UF", "ESTRATO_POF", "TIPO_SITUACAO_REG", "PESO", "PESO_FINAL",
              "RENDA_TOTAL", "COD_INFORMANTE", "V010106", "V010301", "V010303", "V010304")
    domicilios = {}
    unidades = {}
    for r in registros(zip_ibge, inventario["MORADOR"], campos):
        uc = chave(r, UC)
        dom = uc[:2]
        geografia = chave(r, ("UF", "ESTRATO_POF", "TIPO_SITUACAO_REG", "PESO", "PESO_FINAL"))
        renda = moeda(r["RENDA_TOTAL"])
        if dom not in domicilios:
            inserir(db, "domicilios", (*dom, *geografia))
            domicilios[dom] = geografia
        if uc not in unidades:
            inserir(db, "unidades_consumo", (*uc, renda))
            unidades[uc] = renda
        if domicilios[dom] != geografia or unidades[uc] != renda:
            raise ValueError("Dados divergentes dentro do domicílio ou da UC")
        inserir(db, "moradores", (*uc, *chave(r, campos[-5:])))


def fatos(db, zip_ibge, inventario):
    with (ROOT / "codigos_lacteos.csv").open(newline="") as entrada:
        produtos = {}
        for r in csv.DictReader(entrada, delimiter=";"):
            categoria = r["categoria_analitica"]
            nucleo = categoria in NUCLEO
            incerto = categoria.startswith(("Pudins", "Sobremesas genéricas"))
            if (nucleo or incerto) and any(int(r[m]) for m in MODULOS):
                codigo = r["V9001"]
                produtos[codigo.encode()] = "aquisicoes" if nucleo else "classificacao_incerta"
                inserir(db, "produtos", (*chave(r, ("V9001", "descricao_ibge", "categoria_analitica",
                                                     "contexto_ibge", "grupo_ibge", "subgrupo_ibge")),
                                        "conservador" if nucleo else "incerto"))
    campos = (*UC, "COD_INFORMANTE", "QUADRO", "SEQ", "SEQ_PAI", "V9001", "V9002",
              "V8000", "V8000_DEFLA", "DEFLATOR", "COD_IMPUT_VALOR", "FATOR_ANUALIZACAO",
              "V9010", "V9011", "UF", "ESTRATO_POF", "TIPO_SITUACAO_REG", "PESO",
              "PESO_FINAL", "RENDA_TOTAL")
    for modulo in MODULOS:
        for n, r in enumerate(registros(zip_ibge, inventario[modulo], campos, produtos), 1):
            uc = chave(r, UC)
            confere = db.execute("""
                SELECT uf, estrato, situacao, peso, peso_final, renda_centavos
                FROM unidades_consumo JOIN domicilios USING (cod_upa, num_dom)
                WHERE cod_upa=? AND num_dom=? AND num_uc=?
            """, uc).fetchone()
            esperado = (*chave(r, ("UF", "ESTRATO_POF", "TIPO_SITUACAO_REG")),
                        float(r["PESO"]), float(r["PESO_FINAL"]), moeda(r["RENDA_TOTAL"]))
            if confere != esperado:
                raise ValueError(f"Informações divergentes na UC {uc}")
            quadro = int(r["QUADRO"])
            if modulo == "DESPESA_INDIVIDUAL" and quadro != 2:
                raise ValueError("Despesa individual fora do quadro de alimentação")
            inserir(db, produtos[r["V9001"].encode()], (
                f"{modulo}-{n}", modulo, *uc, r.get("COD_INFORMANTE"), quadro,
                r["SEQ"], r.get("SEQ_PAI"), r["V9001"], r["V9002"],
                moeda(r["V8000"]), moeda(r["V8000_DEFLA"]), r["DEFLATOR"],
                r["COD_IMPUT_VALOR"], r["FATOR_ANUALIZACAO"], r.get("V9010"), r.get("V9011"),
                "ausente" if r["V8000"] is None else
                "ignorado" if moeda(r["V8000"]) is None else "informado",
            ))


def validar(db):
    if db.execute("PRAGMA integrity_check").fetchone() != ("ok",) or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Falha de integridade SQLite")
    resultado = {}
    for tabela, esperado in zip(FATOS, ((20130, 74, 13013), (636, 22, 575)), strict=True):
        linhas, produtos = db.execute(f"SELECT COUNT(*),COUNT(DISTINCT v9001) FROM {tabela}").fetchone()
        ucs = db.execute(f"SELECT COUNT(*) FROM (SELECT DISTINCT cod_upa,num_dom,num_uc FROM {tabela})").fetchone()[0]
        if (linhas, produtos, ucs) != esperado:
            raise ValueError(f"Contagens divergentes em {tabela}: {(linhas, produtos, ucs)}")
        if db.execute(f"""SELECT COUNT(*) FROM {tabela}
            WHERE valor_deflacionado_centavos IS NULL OR valor_deflacionado_centavos <= 0
                OR fator_anualizacao != 52
        """).fetchone()[0]:
            raise ValueError(f"Valores oficiais incompletos em {tabela}")
        resultado[tabela] = dict(registros=linhas, codigos=produtos, unidades_consumo=ucs)
    for tabela in ("domicilios", "unidades_consumo", "moradores", "produtos", "formas_aquisicao"):
        resultado[tabela] = db.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
    return resultado


DESCRICOES = {
    "cod_upa": ("COD_UPA", "Código da unidade primária de amostragem.", "código"),
    "num_dom": ("NUM_DOM", "Número do domicílio dentro da UPA.", "código"),
    "num_uc": ("NUM_UC", "Número da unidade de consumo dentro do domicílio.", "código"),
    "uf": ("UF", "Unidade da Federação do domicílio.", "código"),
    "estrato": ("ESTRATO_POF", "Estrato amostral da POF.", "código"),
    "situacao": ("TIPO_SITUACAO_REG", "Situação do domicílio: 1 urbana, 2 rural.", "código"),
    "peso": ("PESO", "Fator de expansão original.", "peso"),
    "peso_final": ("PESO_FINAL", "Fator de expansão ajustado do domicílio, aplicado a cada UC.", "peso"),
    "renda_centavos": ("RENDA_TOTAL", "Rendimento bruto mensal da unidade de consumo (UC); não é renda individual nem apenas monetária.", "centavos de real"),
    "cod_informante": ("COD_INFORMANTE", "Número do informante dentro da UC; ausente na caderneta.", "código"),
    "condicao_uc": ("V010106", "Relação do morador com a pessoa de referência da UC.", "código"),
    "presenca": ("V010301", "Condição de presença no momento da pesquisa.", "código"),
    "idade": ("V010303", "Idade do morador declarada em anos.", "anos"),
    "sexo_nascimento": ("V010304", "Sexo de nascimento registrado pelo IBGE.", "código"),
    "v9001": ("V9001", "Código oficial de oito dígitos do item de aquisição.", "código"),
    "descricao": (None, "Descrição oficial do produto ou da forma, conforme a tabela.", "texto"),
    "categoria": (None, "Agrupamento analítico da Frente C documentado no CSV de códigos.", "texto"),
    "contexto": (None, "Alimentação no domicílio ou fora do domicílio no tradutor oficial.", "texto"),
    "grupo_ibge": (None, "Grupo do tradutor oficial de alimentação de seis dígitos.", "texto"),
    "subgrupo_ibge": (None, "Subgrupo do tradutor oficial de alimentação, quando aplicável.", "texto"),
    "recorte": (None, "Recorte conservador ou classificação incerta.", "texto"),
    "codigo": ("V9002", "Código oficial da forma de aquisição.", "código"),
    "monetaria": ("V9002", "Derivação: 1 monetária, 0 não monetária, vazio para Outra.", "indicador"),
    "id": (None, "Identificador técnico local, formado pelo módulo e sequência da extração.", "texto"),
    "modulo": (None, "Arquivo oficial de origem da linha.", "texto"),
    "quadro": ("QUADRO", "Quadro do questionário em que o item foi registrado.", "código"),
    "seq": ("SEQ", "Número da linha dentro do quadro.", "código"),
    "seq_pai": ("SEQ_PAI", "Sequência do agregado na caderneta, quando há componente.", "código"),
    "v9002": ("V9002", "Forma declarada de aquisição: códigos 1–6 monetários, 7–11 não monetários e 12 outra, sem atribuição monetária.", "código"),
    "valor_corrente_centavos": ("V8000", "Valor observado corrente; componentes podem não ter valor próprio. Sentinelas de ignorado são nulas.", "centavos de real"),
    "valor_deflacionado_centavos": ("V8000_DEFLA", "Valor publicado após correção de preços.", "centavos de real"),
    "deflator": ("DEFLATOR", "Fator de correção de preços publicado; pode estar ausente.", "fator"),
    "imputado": ("COD_IMPUT_VALOR", "Indicador de imputação já realizada pelo IBGE.", "indicador"),
    "fator_anualizacao": ("FATOR_ANUALIZACAO", "Multiplicador anual indicado no microdado.", "fator"),
    "ultimo_mes": ("V9010", "Último mês de realização da despesa em quadros aplicáveis.", "mês"),
    "numero_meses": ("V9011", "Número de meses de realização em quadros aplicáveis.", "meses"),
    "estado_valor_corrente": ("V8000", "Derivação que preserva a distinção entre informado, vazio e ignorado.", "texto"),
}


def exportar(db, destino):
    dicionario = []
    for tabela in (*FATOS, "produtos", "domicilios", "unidades_consumo", "moradores", "formas_aquisicao"):
        cursor = db.execute(f"SELECT * FROM {tabela}")
        with (destino / f"{tabela}.csv").open("w", newline="") as arquivo:
            writer = csv.writer(arquivo)
            writer.writerow([coluna[0] for coluna in cursor.description])
            writer.writerows(cursor)
        total = db.execute(f"SELECT count(*) FROM {tabela}").fetchone()[0]
        for _, nome, tipo, obrigatorio, _, pk in db.execute(f"PRAGMA table_info({tabela})"):
            origem, descricao, unidade = DESCRICOES[nome]
            validos = db.execute(f"SELECT count(*) FROM {tabela} WHERE {nome} IS NOT NULL AND {nome} != ''").fetchone()[0]
            dicionario.append(dict(base="pof", tabela=tabela, nome=nome, tipo=tipo, origem=origem,
                                   descricao=descricao, unidade=unidade, obrigatorio=bool(obrigatorio or pk),
                                   validos=validos, ausentes=total-validos))
    (destino / "dicionario.json").write_text(json.dumps(dicionario, ensure_ascii=False, indent=2) + "\n")
    with (destino / "dicionario.csv").open("w", newline="") as arquivo:
        writer = csv.DictWriter(arquivo, fieldnames=list(dicionario[0]))
        writer.writeheader()
        writer.writerows(dicionario)



def registrar_derivados(pasta):
    arquivos = []
    for arquivo in sorted(pasta.iterdir()):
        with arquivo.open("rb") as entrada:
            arquivos.append({"arquivo": arquivo.name, "bytes": arquivo.stat().st_size,
                             "sha256": hashlib.file_digest(entrada, "sha256").hexdigest()})
    (pasta / "manifesto.json").write_text(json.dumps(arquivos, indent=2) + "\n")

def main():
    verificar_originais()
    inventario = carregar_json("inventario.json")
    destino = ROOT / "tratados"
    destino.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=destino) as temporario:
        tmp = Path(temporario)
        with (closing(sqlite3.connect(tmp / "pof.sqlite3")) as db,
              ZipFile(ROOT / "originais/Dados.zip") as dados):
            db.executescript(SCHEMA.read_text())
            with db:
                moradores(db, dados, inventario)
                fatos(db, dados, inventario)
                resultado = validar(db)
            exportar(db, tmp)
            (tmp / "publicacao.json").write_text(json.dumps(gerar(db), ensure_ascii=False, indent=2) + "\n")
        (tmp / "validacao.json").write_text(json.dumps(resultado, indent=2) + "\n")
        registrar_derivados(tmp)
        for arquivo in tmp.iterdir():
            arquivo.replace(destino / arquivo.name)
    print(json.dumps(resultado, indent=2))


if __name__ == "__main__":
    main()
