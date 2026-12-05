"""Organização e exemplos do OpenAPI, sem alterar a execução dos endpoints."""

import json
from pathlib import Path

from app.services.pof_publica import PUBLICACAO

VISAO = "Visão geral"
MERCADO = "Aquisição e mercado"
PREFERENCIAS = "Preferências dos consumidores"
COMPORTAMENTO = "Comportamento e percepções"
PRODUTOS = "Desenvolvimento de produtos"
DADOS = "Dados, fontes e metodologia"

GRUPOS = [
    {"name": VISAO, "description": "Resultados selecionados e contexto científico das fontes."},
    {"name": MERCADO, "description": "Aquisição, desembolso, ocorrência e domínios da POF. Valores em reais."},
    {"name": PREFERENCIAS, "description": "Sabores e escolhas de ingredientes em Freire, nas unidades publicadas."},
    {"name": COMPORTAMENTO, "description": "Hábitos declarados, motivações, barreiras e corpus textual."},
    {"name": PRODUTOS, "description": "Hipóteses para teste de sobremesas e suas evidências de origem."},
    {"name": DADOS, "description": "Proveniência, completude, qualidade, precisão e catálogo de variáveis."},
]

TEMAS_FREIRE = {
    "resumo": VISAO,
    "sabores": PREFERENCIAS,
    "ingredientes-funcionais": PREFERENCIAS,
    "aplicacoes": PRODUTOS,
    "qualidade": DADOS,
    "indicadores": DADOS,
}

TEMAS_POF = {"painel": VISAO, "metadados": DADOS, "opcoes": DADOS}
ROTAS_COMUNS = {"/fontes", "/preferencias", "/dicionario", "/pof/metadados"}

RECOMENDADAS = {
    "/frente-c/visao-geral": "Comece aqui para obter destaques das fontes, com indicadores próprios.",
    "/pof/publico": "Use para consumir o agregado nacional da POF na prévia.",
    "/pof/analitica/resumo-economico": "Use para comparar aquisição, desembolso e ocorrência no recorte local.",
    "/pof/analitica/geografia": "Use para obter indicadores comparáveis por região, UF ou situação.",
    "/pof/aquisicoes": "Use para consultar e paginar registros do recorte conservador no ambiente local.",
    "/freire/sabores": "Use para investigar sabores. Leia unidade e denominador de cada evidência.",
    "/freire/evidencias": "Use para consultar fichas científicas por tema e estado de validação.",
    "/preferencias": "Use para obter as dez tabelas agregadas de Freire em uma consulta.",
    "/dicionario": "Use para localizar campos por fonte, tabela, dimensão e prioridade.",
}

FILTROS = {
    "categoria": "Categoria de produto da POF. Seleciona linhas, mantendo todas as UCs elegíveis no domínio.",
    "codigo_produto": "Código oficial de oito dígitos da POF, como texto para preservar zeros à esquerda.",
    "regiao": "Grande Região do domicílio. Restringe o domínio de unidades de consumo.",
    "uf": "Código IBGE da UF do domicílio com dois dígitos. Restringe o domínio.",
    "faixa": "Faixa de renda total mensal da UC. Restringe o domínio.",
    "situacao": "Situação do domicílio no domínio. 1 urbana, 2 rural.",
    "forma": "V9002 da POF. Códigos 1–6 monetários, 7–11 não monetários e 12 outra forma.",
    "modulo": "Instrumento de coleta da linha. Caderneta coletiva ou despesa individual.",
    "contexto": "Contexto de alimentação no tradutor da POF, dentro ou fora do domicílio.",
    "recorte": "Conservador ou incerto. Os recortes são calculados separadamente.",
    "limite": "Quantidade máxima de registros devolvidos por página.",
    "offset": "Quantidade de registros anteriores à página, na ordenação pelo identificador local.",
    "tipo_medida": "Natureza da medida em Freire, como contagem de menções ou percentual do corpus.",
    "estado_validacao": "Estado editorial original em Freire. Conferido no PDF, Aproximado, Conflitante ou Indisponível.",
    "ordem": "Ordenação da tabela original ou por frequência de menções.",
    "base": "Fonte das colunas originais. O modo público disponibiliza o catálogo agregado de Freire.",
    "tabela": "Nome técnico da tabela da fonte.",
    "prioridade": "Papel analítico, complementar, metodológico ou técnico da coluna original.",
}

QUERIES = {
    "/pof/aquisicoes": {"uf": "26", "situacao": "2", "limite": 5, "offset": 0},
    "/pof/analitica/geografia": {"dimensao": "uf", "regiao": "Nordeste"},
    "/pof/analitica/contexto": {"dimensao": "contexto", "contexto": "Alimentação fora do domicílio"},
    "/freire/sabores": {"ordem": "frequencia_desc", "tipo_medida": "contagem_de_mencoes"},
    "/freire/evidencias": {"dimensao": "necessidades_e_percepcoes", "estado_validacao": "Conferido no PDF"},
    "/dicionario": {"base": "freire", "tabela": "preferencias_sabores"},
}

DESCRICOES = {
    "/preferencias": "Contrato agregado existente com as dez tabelas e 84 registros. Os estados são editoriais.",
    "/pof/publico": "Tabela nacional fixa arredondada por categoria. Sem filtros ou cruzamentos.",
    "/pof/{indicador}": "Contrato anterior de agregação. Os indicadores categorias e despesas são equivalentes.",
    "/pof/painel": "Contrato do painel atual. Para novos usos, consulte /pof/analitica/ e a visão geral.",
    "/pof/aquisicoes": "Registros paginados do recorte conservador. As chaves domiciliares são omitidas.",
    "/pof/classificacao-incerta": "Recorte incerto paginado, separado dos indicadores conservadores.",
}
NIVEIS = {
    "local": "Disponível no modo local.",
    "publico": "Disponível no modo público.",
    "local_e_publico": "Disponível nos modos local e público, com o escopo de cada modo.",
}

ESTADO_503 = "Fonte necessária à consulta ausente, inválida ou indisponível."
ROTAS_METADADOS = {"/pof/metadados", "/pof/analitica/precisao", "/pof/analitica/indicadores",
                   "/freire/indicadores"}


def grupo(rota):
    if rota.startswith("/frente-c/"):
        return VISAO
    if rota == "/preferencias":
        return PREFERENCIAS
    if rota == "/avaliacoes":
        return COMPORTAMENTO
    if rota.startswith("/amazon/"):
        tema = rota.rsplit("/", 1)[1]
        if tema in {"produtos", "caracteristicas"}:
            return MERCADO
        if tema in {"avaliacoes", "percepcoes", "experiencias", "beneficios"}:
            return COMPORTAMENTO
        return VISAO if tema == "resumo" else DADOS
    if rota.startswith("/fcq/"):
        tema = rota.rsplit("/", 1)[1]
        return VISAO if tema == "resumo" else COMPORTAMENTO if tema in {
            "perfil-socioeconomico", "distribuicao-respostas", "ranking-dimensoes", "cruzamentos"
        } else DADOS
    if rota.startswith("/kowalska/"):
        tema = rota.rsplit("/", 1)[1]
        return {"resumo": VISAO, "avaliacao-sensorial": PRODUTOS, "ensaios-fisico-quimicos": PRODUTOS,
                "ingredientes-desejados": PREFERENCIAS, "metodologia": DADOS, "dicionario": DADOS,
                "auditoria": DADOS, "testes-associacao": DADOS}.get(tema, COMPORTAMENTO)
    if rota.startswith("/freire/"):
        return TEMAS_FREIRE.get(rota.rsplit("/", 1)[1], COMPORTAMENTO)
    if rota.startswith("/pof/"):
        parte = rota.rsplit("/", 1)[1]
        if rota.startswith("/pof/analitica/") and parte in {"qualidade", "precisao", "indicadores"}:
            return DADOS
        return TEMAS_POF.get(parte, MERCADO)
    return DADOS


def acesso(rota):
    if rota in ROTAS_COMUNS:
        return "local_e_publico"
    if rota == "/pof/publico":
        return "publico"
    return "local"


def documentar_parametros(rota, operacao):
    if rota.startswith(("/kowalska/", "/fcq/", "/amazon/")):
        return
    exemplo = QUERIES.get(rota, {})
    for parametro in operacao.get("parameters", []):
        nome = parametro["name"]
        if nome == "dimensao":
            descricao = (
                "Tema da evidência científica." if rota.startswith("/freire/")
                else "Categoria temática da variável original." if rota == "/dicionario"
                else "Agrupamento da POF para a consulta."
            )
        else:
            descricao = FILTROS.get(nome)
        if descricao:
            parametro["description"] = descricao
        if nome in exemplo:
            parametro["example"] = exemplo[nome]


def organizar_openapi(app):
    openapi_original = app.openapi

    def openapi():
        schema = openapi_original()
        if schema.get("x-organizacao-frente-c"):
            return schema
        exemplos_locais = {}
        if app.state.modo == "local":
            from app.fcq.rotas import exemplos as exemplos_fcq
            from app.kowalska.documentacao import exemplos
            exemplos_locais = exemplos() | exemplos_fcq()
        if app.state.modo == "publico":
            bases = schema.get("components", {}).get("schemas", {}).get("Base", {}).get("enum", [])
            if "amazon" in bases:
                bases.remove("amazon")
        for rota, metodos in schema["paths"].items():
            for operacao in metodos.values():
                operacao["tags"] = [grupo(rota)]
                nivel = acesso(rota)
                operacao["x-nivel-acesso"] = nivel
                texto = DESCRICOES.get(rota, operacao.get("description", ""))
                recomendacao = RECOMENDADAS.get(rota)
                operacao["description"] = "\n\n".join(
                    parte for parte in (recomendacao, texto, NIVEIS[nivel]) if parte
                )
                documentar_parametros(rota, operacao)
                respostas = operacao["responses"]
                respostas.setdefault("422", {"description": "Parâmetro desconhecido, repetido, inválido ou incompatível."})
                if rota not in ROTAS_METADADOS and rota != "/avaliacoes":
                    respostas.setdefault("503", {"description": ESTADO_503})
                if rota == "/dicionario" and app.state.modo == "local":
                    documentar_vinculos(respostas["200"])
                documentar_erros(respostas)
                documentar_exemplo(rota, respostas["200"])
                if rota in exemplos_locais:
                    respostas["200"]["content"]["application/json"]["example"] = exemplos_locais[rota]
        schema["x-organizacao-frente-c"] = True
        return schema

    app.openapi = openapi


def documentar_erros(respostas):
    mensagem = {"type": "object", "required": ["detail"], "properties": {"detail": {"type": "string"}}}
    for codigo in ("413", "415", "422", "503"):
        if codigo not in respostas:
            continue
        json_erro = respostas[codigo].setdefault("content", {}).setdefault("application/json", {})
        esquema = json_erro.get("schema")
        if codigo == "422" and esquema:
            json_erro["schema"] = {"oneOf": [esquema, mensagem]}
        else:
            json_erro.setdefault("schema", mensagem)


def documentar_vinculos(resposta):
    resposta.setdefault("headers", {})["Link"] = {
        "description": "Relação related com o catálogo de indicadores derivados da base selecionada.",
        "schema": {"type": "string"},
    }
    resposta["links"] = {
        "indicadoresPof": {"operationRef": "#/paths/~1pof~1analitica~1indicadores/get",
                           "description": "Indicadores derivados da POF, com vínculos a tabelas e campos."},
        "camposAmazon": {"operationRef": "#/paths/~1amazon~1dicionario/get",
                         "description": "Campos e visões do acervo local Amazon."},
        "camposFCQ": {"operationRef": "#/paths/~1fcq~1dicionario/get",
                      "description": "Campos físicos, visões e variáveis lógicas do FCQ."},
        "camposKowalska": {"operationRef": "#/paths/~1kowalska~1dicionario/get",
                           "description": "Campos técnicos e variáveis analíticas de Kowalska."},
        "indicadoresFreire": {"operationRef": "#/paths/~1freire~1indicadores/get",
                              "description": "Indicadores derivados das evidências científicas de Freire."},
    }


def documentar_exemplo(rota, resposta):
    if rota == "/pof/publico":
        caminho = Path(__file__).resolve().parents[1] / "recursos/pof/publicacao.json"
        resposta["content"]["application/json"]["examples"] = {
            "revisaoHomologada": {
                "summary": "Resposta da publicação homologada de 30/11/2026",
                "value": {**json.loads(caminho.read_text(encoding="utf-8")), "metodologia": PUBLICACAO},
            }
        }
    if rota == "/pof/{indicador}":
        from app.services.pof import METODO

        resposta["content"]["application/json"]["examples"] = {
            "totalNacional": {
                "summary": "Resposta de /pof/indicadores na revisão de 30/11/2026",
                "value": {
                    "metodologia": METODO,
                    "dados": [{
                        "grupo": "Total",
                        "registros_amostrais": 20130,
                        "ucs_com_registro": 13013,
                        "ucs_amostrais_dominio": 77292,
                        "despesa_mensal_expandida_rs": 1106045179.28,
                        "despesa_media_mensal_por_uc_rs": 13.90,
                    }],
                },
            }
        }
    if rota == "/pof/analitica/precisao":
        from app.pof_analitica.catalogo import PRECISAO

        resposta["content"]["application/json"]["example"] = PRECISAO.model_dump(mode="json")
    if rota == "/frente-c/visao-geral":
        resposta["content"]["application/json"]["examples"] = {
            "cartaoPof": {
                "summary": "Recorte da resposta com um cartão econômico",
                "value": {
                    "titulo": "Visão geral da Frente C — Aquisição e Mercado",
                    "nivel_acesso": "local",
                    "fontes": [{
                        "id": "pof", "nome": "POF 2024–2025 — IBGE",
                        "referencia": "https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/",
                        "periodo_referencia": "POF 2024–2025. Valores mensalizados. Revisão local de 30/11/2026.",
                        "dominio": "Brasil, todas as UCs do domínio nacional.",
                        "filtros_aplicados": {"recorte": "conservador"}, "estado": "disponivel",
                        "limitacoes": ["Estimativas pontuais com precisão ainda não determinada."],
                    }],
                    "secoes": [{
                        "tema": "contexto_economico", "titulo": "Contexto econômico e de aquisição",
                        "fonte": "pof", "estado": "disponivel", "cartoes": [{
                            "id": "aquisicao_media", "titulo": "Valor médio mensal de aquisição",
                            "descricao": "Recorte conservador nacional da POF.", "fonte": "pof",
                            "resultado": 13.90, "unidade": "R$/UC/mês", "tipo_medida": "estimativa_pontual_ponderada",
                            "denominador": {"valor": 79561636.549339, "unidade": "UCs ponderadas",
                                            "descricao": "Todas as UCs do domínio, inclusive as sem registro."},
                            "estado_resultado": "disponivel", "estado_validacao": None,
                            "precisao_estatistica": "nao_determinada", "margem_editorial": None,
                            "metodologia": "Valor mensal expandido das formas selecionadas ÷ peso do domínio.",
                            "limitacao": "Valor de aquisição não informa preço unitário.",
                            "aplicacao_frente_c": "Comparar a relevância econômica de categorias de referência.",
                            "consulta_detalhada": "/pof/analitica/resumo-economico",
                        }],
                    }],
                },
            },
        }
