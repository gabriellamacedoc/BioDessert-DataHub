import sqlite3
from collections import defaultdict

from app.amazon import repositorio
from app.catalogo.modelos import Dimensao, Prioridade, campo


def tabelas(db):
    objetos = repositorio.objetos(db)
    esquema = {(relacao, linha[1]) for relacao in objetos
               for linha in db.execute("SELECT * FROM pragma_table_info(?)", (relacao,))}
    linhas = db.execute("SELECT * FROM dicionario_dados ORDER BY relacao,variavel").fetchall()
    if esquema != {(linha["relacao"], linha["variavel"]) for linha in linhas}:
        raise sqlite3.DatabaseError("Dicionário Amazon divergente do esquema.")
    grupos, tipos = defaultdict(list), defaultdict(dict)
    for linha in linhas:
        relacao, nome = linha["relacao"], linha["variavel"]
        tecnico = nome in {"parent_asin", "asin", "id", "linha_fonte", "linha_origem"} or nome.endswith("_id")
        dimensao = Dimensao.TECNICOS if tecnico else Dimensao.METODO
        prioridade = Prioridade.TECNICO if tecnico else Prioridade.METODOLOGICO
        objeto = "Visão SQLite" if objetos[relacao] == "view" else "Tabela SQLite"
        grupos[relacao].append(campo(
            nome, nome.replace("_", " ").capitalize(), linha["origem"], linha["unidade"],
            dimensao, prioridade, linha["descricao"], linha["metodo_extracao"],
            "Investigar produtos e experiências do recorte histórico da Amazon.",
            f'{objeto}. {linha["limitacoes"]} Estado de validação: {linha["estado_validacao"]}.',
        ))
        tipo = linha["tipo_sql"].split()[0]
        tipos[relacao][nome] = "INTEGER" if tipo == "INT" else tipo
    return grupos, tipos, {nome for nome, tipo in objetos.items() if tipo == "view"}
