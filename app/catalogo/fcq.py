from collections import defaultdict

from app.catalogo.modelos import Dimensao, Prioridade, campo
from app.fcq import repositorio


def tabelas(db):
    grupos = defaultdict(list)
    tipos = {}
    for linha in repositorio.dicionario(db):
        relacao, nome = linha["relacao"], linha["campo"]
        tecnico = nome == "id" or nome.endswith("_id") or nome in {"id_literal", "linha_excel"}
        dimensao, prioridade = ((Dimensao.TECNICOS, Prioridade.TECNICO) if tecnico else
                                (Dimensao.METODO, Prioridade.METODOLOGICO))
        objeto = "Visão SQLite" if linha["objeto"] == "view" else "Tabela SQLite"
        grupos[relacao].append(campo(
            nome, linha["nome_pt"], linha["nome_original_ou_procedencia"], linha["unidade"],
            dimensao, prioridade, linha["descricao"], "Consulta de metadados e medidas do FCQ com procedência.",
            "Contextualizar motivações gerais de escolha alimentar.",
            f'{objeto}. {linha["validacao"]}. {linha["ausencia"]}',
        ))
        tipos.setdefault(relacao, {})[nome] = linha["tipo_dado"]
    return grupos, tipos
