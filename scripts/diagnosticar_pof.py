"""Diagnóstico descritivo da POF 2024–2025. Lê os ZIPs sem extrair os microdados."""
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile

import xlrd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1] / "data/pof_2024_2025"
ORIG = ROOT / "originais"
SOURCE = ("https://ftp.ibge.gov.br/Orcamentos_Familiares/"
          "Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/")
FAMILY = ("COD_UPA", "NUM_DOM", "NUM_UC")
PERSON = (*FAMILY, "COD_INFORMANTE")
FILES = {
    "Cadastro_de_Produtos.zip": "2026-11-27 13:59",
    "Dados.zip": "2026-11-30 10:00",
    "Documentacao.zip": "2026-11-30 10:00",
    "Leiame_%20Microdados_POF2024_2025.pdf": "2026-11-30 10:00",
    "Memoria_de_Calculo.zip": "2026-11-30 10:00",
    "Porgramas_de_Leitura.zip": "2026-11-30 10:00",
    "Questionarios.zip": "2026-11-30 10:00",
    "Tradutores_das_Tabelas.zip": "2026-11-30 10:00",
}
SHEETS = {
    "MORADOR": "Morador",
    "ALUGUEL_ESTIMADO": "Aluguel Estimado",
    "DESPESA_COLETIVA": "Despesa Coletiva",
    "CADERNETA_COLETIVA": "Caderneta Coletiva",
    "DESPESA_INDIVIDUAL": "Despesa Individual",
    "RENDIMENTO_TRABALHO": "Rendimento do Trabalho",
    "OUTROS_RENDIMENTOS": "Outros Rendimentos",
    "PESOS_REPLICACAO": "Pesos de Replicação",
}
PREFIX = {
    "Iogurtes (inclui petit suisse conforme cadastro)": "379012 379039 379040 379048 379049 379050 379092 379107 402020 402086 402087",
    "Leites fermentados": "379076 402053",
    "Bebidas lácteas": "379104",
    "Coalhadas": "379014 379072 379115 402054 402088",
    "Pudins (base láctea não confirmada para todo código)": "369026 369108 369109",
    "Cremes de leite e natas": "379010 379032 379047 379056 379087 379097 379103",
    "Doce de leite": "369043 369112 369113 369151",
    "Chantilly (base não especificada)": "379011 379057 379058",
    "Sobremesas genéricas (base não especificada)": "369025 369027 369073 369110 369111 369126 369127 369161",
    "Misturas para sobremesas (base não especificada)": "369028",
    "Sorvetes e similares (base não especificada)": "369005 369096 369097 369152 402017 402018 402078",
    "Alternativas de soja": "379075",
    "Requeijões (referência adjacente)": "379029 379065 379093",
}
GROUPS = {code: label for label, codes in PREFIX.items() for code in codes.split()}
EXACT = {
    **dict.fromkeys(("37901301", "37901302", "37901304", "37901308", "37901309", "37908602"), "Leites fermentados"),
    **dict.fromkeys(("37901303", "37901305", "37901306", "37901307", "37908601"), "Bebidas lácteas"),
    "40202106": "Pudins (base láctea não confirmada para todo código)",
    "40209510": "Pudins (base láctea não confirmada para todo código)",
    "37902308": "Alternativas de soja",
    "36904806": "Sorvetes e similares (base não especificada)",
    "36911406": "Sorvetes e similares (base não especificada)",
    "40202133": "Sobremesas genéricas (base não especificada)",
    "40209409": "Sobremesas genéricas (base não especificada)",
}
CORE = {
    "Iogurtes (inclui petit suisse conforme cadastro)", "Leites fermentados",
    "Bebidas lácteas", "Coalhadas", "Cremes de leite e natas", "Doce de leite",
}


def key(row, names):
    return tuple(row[name] for name in names)


def workbook():
    with ZipFile(ORIG / "Documentacao.zip") as archive:
        name = next(name for name in archive.namelist() if name.startswith("Dicion"))
        return xlrd.open_workbook(file_contents=archive.read(name))


def layouts():
    book = workbook()
    result = {}
    for table, name in SHEETS.items():
        sheet = book.sheet_by_name(name)
        fields = []
        for row in range(sheet.nrows):
            start, width, _, variable, description, _ = sheet.row_values(row)
            if isinstance(start, (int, float)):
                fields.append((str(variable).strip(), int(start) - 1, int(width), description))
        result[table] = fields
    return result


def codes():
    result = {}
    with ZipFile(ORIG / "Cadastro_de_Produtos.zip") as archive:
        with BytesIO(archive.read(archive.namelist()[0])) as data:
            book = load_workbook(data, read_only=True, data_only=True)
            for questionnaire, frame, code, description in book.active.iter_rows(min_row=2, values_only=True):
                if questionnaire not in (2, 3, 4) or not code:
                    continue
                code = str(int(code))
                label = EXACT.get(code) or GROUPS.get(code[:6])
                if re.search(r"\bK(?:E|É|Ê)?FIR\b|\bQUEFIR\b", description, re.I):
                    label = "Kefir"
                if re.search(r"SOBREMESA.*L[ÁA]CTEA", description, re.I):
                    label = "Sobremesas explicitamente lácteas"
                if label:
                    assert code not in result, code
                    result[code] = (int(questionnaire), frame, description, label)
            book.close()
    return result


def food_translator():
    with ZipFile(ORIG / "Tradutores_das_Tabelas.zip") as archive:
        name = next(name for name in archive.namelist() if name.startswith("Tradutor_Alimenta"))
        book = xlrd.open_workbook(file_contents=archive.read(name))
        sheet = book.sheet_by_index(0)
        return {str(int(code)): (scope, group, subgroup)
                for code, _, _, _, _, scope, _, group, _, subgroup
                in (sheet.row_values(i) for i in range(1, sheet.nrows))
                if isinstance(code, (int, float))}


def manifest():
    records = []
    for name, updated in FILES.items():
        path = ORIG / name
        with path.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()
        members = []
        if path.suffix == ".zip":
            with ZipFile(path) as archive:
                members = [{"arquivo": member.filename, "bytes": member.file_size}
                           for member in archive.infolist()]
                if name != "Dados.zip":
                    assert archive.testzip() is None, name
        else:
            with path.open("rb") as file:
                assert file.read(5) == b"%PDF-"
        records.append({"arquivo": name, "url": SOURCE + quote(name, safe="%"),
                        "atualizacao_indice_ibge": updated, "bytes": path.stat().st_size,
                        "sha256": digest, "conteudo_zip": members})
    return records


def measure(rows, residents, families_with_residents, homes):
    families = {key(row, FAMILY) for row in rows}
    households = {family[:2] for family in families}
    people = {key(row, PERSON) for row in rows if "COD_INFORMANTE" in row
              and all(key(row, PERSON))}
    return {
        "registros": len(rows),
        "codigos_v9001": len({row["V9001"] for row in rows}),
        "itens_prefixo_6": len({row["V9001"][:6] for row in rows}),
        "uc": len(families),
        "domicilios": len(households),
        "informantes": len(people) if any("COD_INFORMANTE" in row for row in rows) else None,
        "informantes_sem_morador": len(people - residents) if people else None,
        "uc_sem_morador": len(families - families_with_residents),
        "domicilios_sem_peso_replicacao": len(households - homes),
    }


def save(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def main():
    catalog = codes()
    translator = food_translator()
    fields = layouts()
    metadata = manifest()
    save("manifesto.json", metadata)
    inventory = {}
    details = {}
    residents, homes = set(), set()
    matches = defaultdict(list)
    with ZipFile(ORIG / "Dados.zip") as archive:
        members = {Path(name).stem: name for name in archive.namelist() if name.lower().endswith(".txt")}
        assert members.keys() == fields.keys(), members.keys()
        for table, layout in fields.items():
            name = members[table]
            columns = {field: slice(start, start + width) for field, start, width, _ in layout}
            expected = max(column.stop for column in columns.values())
            lengths = Counter()
            missing = Counter()
            widths = {"COD_UPA": 9, "NUM_DOM": 2, "NUM_UC": 1, "COD_INFORMANTE": 2}
            selected_keys = set()
            selected_lines = set()
            quality = Counter()
            form = Counter()
            selected = matches[table]
            with archive.open(name) as source:
                for raw in source:
                    line = raw.rstrip(b"\r\n")
                    lengths[len(line)] += 1
                    if table in ("MORADOR", "PESOS_REPLICACAO"):
                        names = PERSON if table == "MORADOR" else FAMILY[:2]
                        identity = tuple(line[columns[k]].strip().decode().zfill(widths[k]) for k in names)
                        (residents if table == "MORADOR" else homes).add(identity)
                    if table not in ("CADERNETA_COLETIVA", "DESPESA_COLETIVA", "DESPESA_INDIVIDUAL"):
                        continue
                    code = line[columns["V9001"]].strip().decode()
                    if code not in catalog:
                        continue
                    row = {field: line[span].strip().decode() for field, span in columns.items()}
                    for field, width in widths.items():
                        if row.get(field):
                            row[field] = row[field].zfill(width)
                    selected.append(row)
                    names = PERSON if "COD_INFORMANTE" in row else FAMILY
                    identity = key(row, (*names, "QUADRO", "SEQ"))
                    quality["chave_incompleta"] += not all(identity)
                    quality["chave_repetida_excedente"] += identity in selected_keys
                    quality["linha_identica_excedente"] += line in selected_lines
                    selected_keys.add(identity)
                    selected_lines.add(line)
                    missing.update(field for field, value in row.items() if value in ("", "."))
                    form[row["V9002"]] += 1
                    for field in ("V8000", "V8000_DEFLA"):
                        value = row[field]
                        if value not in ("", "."):
                            number = Decimal(value.replace(",", "."))
                            quality[field + "_ignorado"] += number == Decimal("9999999.99")
                            quality[field + "_negativo"] += number < 0
                            quality[field + "_zero"] += number == 0
                    quality["imputado_ibge"] += row["COD_IMPUT_VALOR"] == "1"
                    quality["uf_diverge_upa"] += row["UF"] != row["COD_UPA"][:2]
                    quality["forma_fora_dominio"] += bool(row["V9002"]) and int(row["V9002"]) not in range(1, 13)
                    quality["situacao_fora_dominio"] += row["TIPO_SITUACAO_REG"] not in ("1", "2")
                    quality["peso_final_nao_positivo"] += bool(row["PESO_FINAL"]) and Decimal(row["PESO_FINAL"].replace(",", ".")) <= 0
                    quality["componente_agregado"] += bool(row.get("SEQ_PAI")) and int(row["SEQ_PAI"]) != 0
            inventory[table] = {
                "arquivo": name, "registros": sum(lengths.values()),
                "larguras_observadas": dict(lengths), "largura_dicionario": expected,
                "variaveis": [{"codigo": field, "inicio": start + 1, "largura": width,
                               "descricao": description}
                              for field, start, width, description in layout],
            }
            if table in ("CADERNETA_COLETIVA", "DESPESA_COLETIVA", "DESPESA_INDIVIDUAL"):
                details[table] = {"ausentes": dict(missing), "qualidade": dict(quality),
                                  "formas_aquisicao": dict(form)}
    families_with_residents = {person[:3] for person in residents}

    def summarize(rows):
        return measure(rows, residents, families_with_residents, homes)

    all_rows = [row for rows in matches.values() for row in rows]
    for table in details:
        details[table].update(summarize(matches[table]))
    counts = {table: Counter(row["V9001"] for row in matches[table]) for table in details}
    categories = {}
    for category in sorted(set(PREFIX) | {"Kefir", "Sobremesas explicitamente lácteas"}):
        by_table = {table: summarize([row for row in matches[table]
                                      if catalog[row["V9001"]][3] == category])
                    for table in details}
        categories[category] = {
            "codigos_no_cadastro": sum(item[3] == category for item in catalog.values()),
            "total": summarize([row for row in all_rows if catalog[row["V9001"]][3] == category]),
            "por_tabela": by_table,
        }
    save("inventario.json", inventory)
    save("contagens.json", {
        "moradores_chaves_distintas": len(residents), "domicilios_pesos_distintos": len(homes),
        "total": summarize(all_rows),
        "nucleo": summarize([r for r in all_rows if catalog[r["V9001"]][3] in CORE]),
        "nucleo_por_tabela": {table: summarize([r for r in matches[table]
                                                if catalog[r["V9001"]][3] in CORE])
                             for table in details},
        "por_tabela": details, "categorias": categories,
    })
    with (ROOT / "codigos_lacteos.csv").open("w", newline="") as output:
        writer = csv.writer(output, delimiter=";")
        writer.writerow(["V9001", "questionario", "quadro_cadastro", "descricao_ibge",
                         "categoria_analitica", "contexto_ibge", "grupo_ibge", "subgrupo_ibge", *counts])
        for code, (questionnaire, frame, description, category) in sorted(catalog.items()):
            writer.writerow([code, questionnaire, frame, description, category,
                             *translator.get(code[:6], ("", "", "")),
                             *(counter[code] for counter in counts.values())])


if __name__ == "__main__":
    main()
