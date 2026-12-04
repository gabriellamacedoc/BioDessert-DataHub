"""Consultas agregadas; nenhuma projeção de linhas de participantes."""
from collections import defaultdict
from fastapi import HTTPException

from app.fcq import repositorio as repo
from app.fcq.modelos import Pagina

MIN_GRUPO = 5
PROTECAO = (
    "Somente um estrato demográfico por consulta. Grupos de perfil abaixo de 5 pessoas e "
    "cruzamentos abaixo de 5 respostas válidas são omitidos. Quando há omissão em uma partição, "
    "também é omitido o menor grupo elegível pela base total, com desempate pelo código. "
    "A proteção é aplicada antes de filtros e paginação. Idade usa faixas e os códigos são os do XLS. "
    "A supressão complementar dificulta a reconstrução de um grupo por diferença dos totais; "
    "não elimina todos os riscos de inferência com informação externa."
)
LIMITACOES = [
    "Amostra transversal de conveniência da região de Limeira, SP, em 2019; sem representatividade nacional.",
    "Motivações gerais de escolha alimentar; o instrumento não mede preferências por produtos lácteos.",
    "Escores depositados exclusivamente marginais. A concordância por Id entre as planilhas não foi validada.",
    "Trinta vínculos item–coluna são aproximados; seis permanecem indisponíveis.",
    "Renda e escolaridade divergem do Codebook; código de sexo 2 sem classificação e idades divergentes preservadas.",
]
METODO = (
    "Questionário presencial em papel na região de Limeira, com recrutamento por conveniência. "
    "O resumo cita janeiro–julho de 2019 e os métodos fevereiro–julho. "
    "Estatísticas descritivas usam respostas inteiras de 1 a 7 ou escores válidos, conforme o escopo."
)
INCOMPATIBILIDADE = (
    "A descrição do depósito anuncia exclusão de casos incompletos, mas as duas planilhas têm 525 linhas. "
    "Na auditoria, apenas uma linha coincidiu nos oito escores recalculados por Id. "
    "O DataHub não vincula os escores depositados ao perfil e não redistribui escores."
)
ESCALA = ["Discordo fortemente", "Discordo moderadamente", "Discordo ligeiramente",
          "Nem concordo nem discordo", "Concordo ligeiramente", "Concordo moderadamente", "Concordo fortemente"]
DEMOGRAFIA = ("sexo", "faixa_etaria", "estado_civil", "filhos", "escolaridade", "renda")

# A visão de perfil conserva idade exata internamente. Na API, somente faixas.
PERFIL_SQL = """
WITH comum AS (
 SELECT variavel_id, CAST(codigo_original AS TEXT) AS grupo, rotulo_pt, estado,n,n_base,pct_base
 FROM v_fcq_perfil_socioeconomico WHERE variavel_id<>'idade'
), faixas AS (
 SELECT grupo,COUNT(*) AS n FROM v_fcq_estratos_brutos WHERE estrato='faixa_etaria' GROUP BY grupo
)
SELECT * FROM comum
UNION ALL SELECT 'faixa_etaria',grupo,grupo,
 CASE WHEN grupo IS NULL THEN 'ausente' WHEN grupo='<18' THEN 'conflitante' ELSE 'observado' END,
 n,SUM(n) OVER(),100.0*n/SUM(n) OVER() FROM faixas
"""
MAPA_SQL = """
SELECT v.id AS variavel_id,v.nome_original AS coluna_original,i.ordem_pdf,i.enunciado_original,i.enunciado_pt,
 COALESCE(m.estado,'indisponivel') AS estado_validacao
FROM fcq_variavel v LEFT JOIN fcq_mapa_item_coluna m ON m.variavel_id=v.id
LEFT JOIN fcq_item i ON i.ordem_pdf=m.item_ordem_pdf WHERE v.classe='item_bruto'
"""


def pagina(linhas, filtros, denominador=None, nota=None):
    return Pagina(total=len(linhas), limite=filtros.limite, offset=filtros.offset,
                  dados=linhas[filtros.offset:filtros.offset + filtros.limite], denominador=denominador, nota=nota)


def item_id(item):
    if item is None:
        return None
    codigo = item.lower().replace("fcq#", "fcq_", 1)
    prefixo, _, numero = codigo.partition("_")
    if prefixo != "fcq" or not numero.isdecimal() or not 1 <= int(numero) <= 36:
        raise HTTPException(422, "Informe um item entre FCQ#1 e FCQ#36.")
    return f"fcq_{int(numero):02}"


def verificar_dimensao(db, dimensao, estrutura=None):
    if dimensao is None:
        return
    linha = db.execute("SELECT estrutura FROM fcq_dimensao WHERE id=?", (dimensao,)).fetchone()
    if not linha or (estrutura is not None and linha[0] != estrutura):
        raise HTTPException(422, "Dimensão inexistente ou incompatível com a consulta.")


def demografia(filtros):
    selecoes = [(nome, getattr(filtros, nome)) for nome in DEMOGRAFIA if getattr(filtros, nome) is not None]
    if len(selecoes) > 1:
        raise HTTPException(422, "Selecione apenas um estrato demográfico por consulta.")
    return selecoes[0] if selecoes else (None, None)


def proteger_particoes(linhas, chaves, suporte, base):
    particoes = defaultdict(list)
    for linha in linhas:
        particoes[tuple(linha[chave] for chave in chaves)].append(linha)
    liberadas = []
    for particao in particoes.values():
        elegiveis = [linha for linha in particao if linha[suporte] >= MIN_GRUPO]
        if elegiveis and len(elegiveis) < len(particao):
            complementar = min(elegiveis, key=lambda linha: (linha[base], linha["grupo"] or ""))
            elegiveis.remove(complementar)
        liberadas.extend(elegiveis)
    return liberadas


def filtro_grupo(linha, estrato, grupo, chave):
    return estrato is None or (linha[chave] == estrato and
                               (grupo is None or (linha["grupo"] or "ausente") == grupo))


def contexto(db):
    fonte, = repo.consultar(db, "SELECT * FROM fcq_fonte")
    return {"fonte": fonte, "metodologia": METODO, "limitacoes": LIMITACOES,
            "incompatibilidade_planilhas": INCOMPATIBILIDADE, "protecao_grupos": PROTECAO,
            "referencias": [
                "Marsola CM, Cunha LM, Carvalho-Ferreira JP, da Cunha DT (2020). "
                "Factors Underlying Food Choice Motives in a Brazilian Sample: The Association with Socioeconomic Factors and Risk Perceptions about Chronic Diseases. Foods 9(8):1114.",
                "Marsola CM, Cunha LM, Carvalho-Ferreira JP, da Cunha DT (2022; on-line 2021). "
                "A dataset of food choice motives among adults consumers in Brazil: The use of Food Choice Questionnaire. Data in Brief 40:107703.",
            ]}


def qualidade(db):
    # A visão por questionário só alimenta agregados. A coordenada original fica no banco local.
    linhas = repo.consultar(db, "SELECT * FROM v_fcq_qualidade_base ORDER BY origem")
    return {"dados": linhas, "denominador": "n_celulas por origem; n_registros para completude.",
            "limitacoes": LIMITACOES, "incompatibilidade_planilhas": INCOMPATIBILIDADE}


def resumo(db):
    return {**contexto(db), "inventario": {"tabelas": 12, "visoes": 10, "campos_documentados": 168,
                                         "campos_logicos": 51},
            "qualidade": qualidade(db)["dados"],
            "dimensoes": {"originais": 9, "depositadas": 8}, "itens": 36}


def metodologia(db):
    return {**contexto(db), "escala": dict(enumerate(ESCALA, 1)),
            "validade": "Valores inválidos e ausentes ficam fora de médias, medianas, DP e percentuais sobre válidos.",
            "denominadores": "n_base inclui válidos, ausentes e inválidos; n_validos é a base dos cálculos. DP usa n_validos − 1.",
            "arquivos": repo.consultar(db, "SELECT nome_original,sha256,aba,linhas_dados,colunas,paginas FROM fcq_arquivo ORDER BY id")}


def questionario(db):
    return {"escala": dict(enumerate(ESCALA, 1)), "itens": 36, "dimensoes_originais": 9,
            "ordem": "A posição no PDF não corresponde ao número da coluna FCQ# do XLS.",
            "mapa": repo.consultar(db, "SELECT estado AS estado_validacao,COUNT(*) AS n FROM fcq_mapa_item_coluna GROUP BY estado")}


def perfil(db, filtros):
    estrato, grupo = demografia(filtros)
    linhas = proteger_particoes(repo.consultar(db, PERFIL_SQL), ("variavel_id",), "n", "n")
    dados = [r for r in linhas if filtro_grupo(r, estrato, grupo, "variavel_id")
             and (filtros.estado_validacao is None or r["estado"] == filtros.estado_validacao)]
    dados.sort(key=lambda r: (r["variavel_id"], r["grupo"] is None, r["grupo"] or ""))
    return pagina(dados, filtros, "n_base: todas as linhas da planilha bruta, inclusive ausências.",
                  PROTECAO + " A auditoria documenta a existência de códigos sem confirmação e idades divergentes.")


def dimensoes(db, filtros):
    verificar_dimensao(db, filtros.dimensao)
    dados = repo.consultar(db, "SELECT d.*,m.n_itens FROM fcq_dimensao d LEFT JOIN "
                          "(SELECT dimensao_id,COUNT(*) AS n_itens FROM fcq_dimensao_item GROUP BY 1) m "
                          "ON m.dimensao_id=d.id ORDER BY d.estrutura DESC,d.ordem")
    return pagina([r for r in dados if (not filtros.dimensao or r["id"] == filtros.dimensao)
                   and (not filtros.estrutura or r["estrutura"] == filtros.estrutura)], filtros,
                  nota="A composição dos escores no XLS é aproximada; a composição nutricional diverge da tabela do artigo.")


def membros(db, dimensao):
    return {r[0] for r in db.execute("SELECT item_ordem_pdf FROM fcq_dimensao_item WHERE dimensao_id=?", (dimensao,))}


def itens(db, filtros):
    verificar_dimensao(db, filtros.dimensao)
    alvo = item_id(filtros.item)
    ordens = membros(db, filtros.dimensao)
    dados = repo.consultar(db, "SELECT i.ordem_pdf,i.dimensao_original_id,i.enunciado_original,i.enunciado_pt,i.pagina_pdf,"
                           "v.id AS variavel_id,v.nome_original AS coluna_original,m.estado AS estado_validacao,m.evidencia "
                           "FROM fcq_item i JOIN fcq_mapa_item_coluna m ON m.item_ordem_pdf=i.ordem_pdf "
                           "LEFT JOIN fcq_variavel v ON v.id=m.variavel_id ORDER BY i.ordem_pdf")
    return pagina([r for r in dados if (alvo is None or r["variavel_id"] == alvo)
                   and (not filtros.dimensao or r["ordem_pdf"] in ordens)
                   and (not filtros.estado_validacao or r["estado_validacao"] == filtros.estado_validacao)], filtros,
                  nota="Seis itens sem correspondência individual; suas colunas não recebem significado presumido.")


def selecionar_itens(db, filtros):
    verificar_dimensao(db, filtros.dimensao)
    alvo = item_id(filtros.item)
    ordens = membros(db, filtros.dimensao)
    return {r["variavel_id"]: r for r in repo.consultar(db, MAPA_SQL)
            if (not alvo or r["variavel_id"] == alvo)
            and (not filtros.dimensao or r["ordem_pdf"] in ordens)
            and (not filtros.estado_validacao or r["estado_validacao"] == filtros.estado_validacao)}


def distribuicao(db, filtros):
    mapa = selecionar_itens(db, filtros)
    linhas = repo.consultar(db, "SELECT * FROM v_fcq_distribuicao_respostas ORDER BY variavel_id,resposta")
    dados = [{**r, "item": mapa[r["variavel_id"]]} for r in linhas if r["variavel_id"] in mapa]
    if filtros.ordem == "frequencia_desc":
        dados.sort(key=lambda r: -r["n"])
    return pagina(dados, filtros, "n_validos por item; n_base inclui inválidos e ausentes.")


def estatisticas(db, filtros):
    if filtros.escopo in ("escore_depositado", "perfil_bruto") and (filtros.item or filtros.estado_validacao):
        raise HTTPException(422, "Filtros de item ou validação de vínculo aplicam-se somente a respostas brutas.")
    if filtros.escopo == "perfil_bruto" and filtros.dimensao:
        raise HTTPException(422, "O perfil não possui dimensão FCQ.")
    verificar_dimensao(db, filtros.dimensao, "depositada" if filtros.escopo == "escore_depositado" else None)
    mapa = selecionar_itens(db, filtros)
    dados = []
    for linha in repo.consultar(db, "SELECT * FROM v_fcq_estatisticas WHERE escopo<>'cruzamento_bruto' ORDER BY escopo,medida"):
        escopo = linha["escopo"]
        if filtros.escopo and filtros.escopo != escopo:
            continue
        if escopo == "item_bruto":
            if linha["medida"] in mapa:
                dados.append({**linha, "item": mapa[linha["medida"]]})
        elif not filtros.item and not filtros.estado_validacao and (not filtros.dimensao or linha["medida"] == filtros.dimensao):
            if escopo == "perfil_bruto":
                linha.update(minimo=None, maximo=None)
            dados.append(linha)
    if filtros.ordem == "media_desc":
        dados.sort(key=lambda r: (r["escopo"], r["media"] is None, -(r["media"] or 0)))
    return pagina(dados, filtros, "n_validos para média e mediana; n_validos − 1 para DP amostral.", LIMITACOES[2])


def escores(db, filtros):
    verificar_dimensao(db, filtros.dimensao, "depositada")
    dados = repo.consultar(db, "SELECT e.*,d.nome_pt AS dimensao FROM v_fcq_distribuicao_escores e "
                          "JOIN fcq_dimensao d ON d.id=e.dimensao_id "
                          "WHERE (? IS NULL OR e.dimensao_id=?) ORDER BY e.dimensao_id,e.valor_original",
                          (filtros.dimensao, filtros.dimensao))
    if filtros.ordem == "frequencia_desc":
        dados.sort(key=lambda r: -r["n"])
    return pagina(dados, filtros, "n_validos: escores preenchidos por dimensão. Percentual nulo para ausentes.", LIMITACOES[2])


def ranking(db, filtros):
    verificar_dimensao(db, filtros.dimensao, "depositada")
    dados = repo.consultar(db, "SELECT f.*,d.nome_pt AS dimensao FROM v_fcq_importancia_fatores f "
                          "JOIN fcq_dimensao d ON d.id=f.dimensao_id "
                          "WHERE (? IS NULL OR f.dimensao_id=?) ORDER BY f.ordem_media,f.dimensao_id",
                          (filtros.dimensao, filtros.dimensao))
    return pagina(dados, filtros, "n_validos por dimensão; escore ≥6 é um limiar descritivo.", LIMITACOES[2])


def cruzamentos(db, filtros):
    estrato, grupo = demografia(filtros)
    if filtros.estrato and estrato and filtros.estrato != estrato:
        raise HTTPException(422, "O grupo selecionado deve pertencer ao estrato solicitado.")
    estrato = estrato or filtros.estrato
    mapa = selecionar_itens(db, filtros)
    linhas = repo.consultar(db, "SELECT * FROM v_fcq_cruzamentos_brutos ORDER BY variavel_id,estrato,grupo")
    protegidas = proteger_particoes(linhas, ("variavel_id", "estrato"), "n_validos", "n_base")
    dados = [{**r, "item": mapa[r["variavel_id"]]} for r in protegidas
             if r["variavel_id"] in mapa and filtro_grupo(r, estrato, grupo, "estrato")]
    if filtros.ordem == "media_desc":
        dados.sort(key=lambda r: -r["media"])
    return pagina(dados, filtros, "n_validos por grupo e item. DP usa n_validos − 1.",
                  "Cruzamentos exploratórios da planilha bruta. " + PROTECAO)


def dicionario(db, filtros):
    dados = [r for r in repo.dicionario(db) if (not filtros.tabela or r["relacao"] == filtros.tabela)
             and (not filtros.objeto or r["objeto"] == filtros.objeto)]
    return {**pagina(dados, filtros).model_dump(),
            "variaveis_logicas": repo.consultar(db, "SELECT * FROM fcq_variavel ORDER BY classe,id"),
            "campos_tabelas": 90, "campos_visoes": 78,
            "codigos": repo.consultar(db, "SELECT * FROM fcq_codigo ORDER BY variavel_id,sistema,codigo")}


def auditoria(db, filtros):
    # Notas que contêm a linha ou o valor de uma pessoa são substituídas por contagens temáticas.
    gerais = repo.consultar(db, "SELECT id,tema,estado,arquivo_id,variavel_id,n_ocorrencias,descricao,evidencia "
                            "FROM fcq_auditoria WHERE linha_excel IS NULL ORDER BY id")
    for nota in gerais:
        if nota.pop("id") == "idade_artigo":
            nota["descricao"] = ("As faixas etárias do XLS divergem da Tabela 1, e há ausência de idade e "
                                  "registros fora do intervalo indicado no depósito.")
    agregadas = repo.consultar(db, "SELECT tema,estado,arquivo_id,CASE WHEN COUNT(*)>=? THEN COUNT(*) END AS n_ocorrencias "
                               "FROM fcq_auditoria WHERE linha_excel IS NOT NULL "
                               "GROUP BY tema,estado,arquivo_id ORDER BY tema", (MIN_GRUPO,))
    return pagina([r for r in gerais + agregadas if not filtros.estado_validacao or r["estado"] == filtros.estado_validacao],
                  filtros, nota="Ocorrências individuais agrupadas por tema, sem coordenadas ou valores pessoais.")
