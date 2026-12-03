from collections import defaultdict

from app.catalogo.modelos import CategoriaAusencia, Dimensao, Prioridade, campo
from app.kowalska import repositorio
from app.kowalska.servico import natureza


def tabelas(db):
    grupos = defaultdict(list)
    for linha in repositorio.ler_dicionario(db):
        papel = natureza(linha)
        dimensao, prioridade = {
            "campo_tecnico": (Dimensao.TECNICOS, Prioridade.TECNICO),
            "medida": (Dimensao.PERCEPCOES, Prioridade.ANALITICO),
            "metadado": (Dimensao.METODO, Prioridade.METODOLOGICO),
        }[papel]
        grupos[linha["tabela"]].append(campo(
            linha["campo"], linha["nome_pt"], linha["nome_original"], linha["unidade_medida"],
            dimensao, prioridade, linha["descricao"],
            "Consulta de agregados ou metadados científicos com a procedência do artigo.",
            "Análise de consumo e mercado de lácteos com o recorte publicado por Kowalska et al.",
            f'{linha["limitacoes"]} Localização no artigo: {linha["localizacao_artigo"]}.',
            "Campo ausente na publicação ou não aplicável à estrutura do registro.",
            (CategoriaAusencia.ESTRUTURAL, CategoriaAusencia.INDISPONIVEL),
        ))
    return grupos
