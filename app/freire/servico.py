from collections import Counter, defaultdict

from app.catalogo.freire import TEMAS
from app.freire.conteudo import (
    APLICACOES, DESTAQUES, DIMENSOES, INTERPRETACOES, LIMITACOES, PERCEPCOES, QUALITATIVAS,
    REFERENCIAS_SINTESES, SENSORIAIS, identificador,
)
from app.freire.modelos import (
    AplicacoesProduto, CatalogoIndicadores, Conflito, ConteudoClasse, Destaque, Dimensao,
    Estado, Evidencia, FiltrosMedida, GrupoEvidencias, IndicadorDerivado, ListaEvidencias,
    Qualidade, Referencia, ResumoPesquisa, VersaoConflito, VinculoCatalogo,
)

PERFIL = "perfil_demografico"
HABITOS = "habitos_consumo"
ESTUDO = "estudos_cientificos"
VERSOES = {
    "escolaridade_texto": "Escolaridade no texto da seção 3.5, p. 9",
    "escolaridade_figura": "Escolaridade na Figura 6E, p. 10, por leitura editorial",
    "habitos_metodos": "Frequência de consumo na seção 2.1, p. 2",
    "habitos_resultados": "Frequência de consumo na seção 3.5, p. 9, com referência à Figura 6F",
}
CAMPOS_NUMERICOS = (
    "frequencia_absoluta", "frequencia_aproximada", "unidade", "denominador", "percentual",
    "incerteza_aproximada",
)


def vinculo(tabela, *campos):
    return VinculoCatalogo(tabela=tabela, campos=list(campos),
                           consulta=f"/dicionario?base=freire&tabela={tabela}")


def versao_conflito(tabela, linha):
    if tabela == HABITOS:
        return {2: "habitos_metodos", 9: "habitos_resultados"}.get(linha["pagina"])
    if tabela == PERFIL and linha["categoria"] == "Escolaridade":
        return {9: "escolaridade_texto", 10: "escolaridade_figura"}.get(linha["pagina"])
    return None


def origem_evidencia(tabela, linha):
    metodo = linha.get("metodo_extracao")
    if tabela == ESTUDO:
        suporte = "ficha_do_estudo"
    elif metodo.startswith("Interpolação visual"):
        suporte = "figura"
    elif metodo.startswith("Aproximação no próprio texto"):
        suporte = "texto_aproximado"
    elif tabela in (QUALITATIVAS, "classes_tematicas", "limitacoes_estudos"):
        suporte = "sintese_editorial"
    else:
        suporte = "texto"
    return Referencia(
        tabela=tabela, id_registro=linha["id"], doi=linha["doi"], pagina=linha.get("pagina"),
        referencia_artigo=linha.get("tabela_figura") or linha["referencia"],
        metodo_extracao=metodo, suporte=suporte,
    )


def descrever_resultado(linha, origem):
    if linha.get("descricao"):
        return linha["descricao"]
    if linha.get("frequencia_absoluta") is not None:
        return f'{linha["frequencia_absoluta"]} {linha["unidade"]}'
    if linha.get("frequencia_aproximada") is not None:
        if origem.suporte == "texto_aproximado":
            return linha.get("observacoes") or f'Aproximadamente {linha["frequencia_aproximada"]} {linha["unidade"]}'
        return f'Aproximadamente {linha["frequencia_aproximada"]} {linha["unidade"]}'
    return "Resultado quantitativo indisponível."


def ficha_estudo(linha):
    return Evidencia(
        id=identificador(ESTUDO, linha["id"]), dimensao=Dimensao.ESTUDO, dimensoes_relacionadas=[],
        categoria=None, variavel="Desenho e amostra do estudo", resultado=linha["titulo"],
        valor_exato=None, valor_aproximado=None, unidade_original=None,
        tipo_medida=DIMENSOES[ESTUDO][1], denominador=None, origem_denominador=None,
        percentual_publicado=None, margem_editorial=None, estado_validacao=linha["status_validacao"],
        origem=origem_evidencia(ESTUDO, linha), interpretacao_cientifica=linha["metodologia"],
        aplicacao_frente_c="Contextualizar os resultados declarados antes de formular hipóteses de produto.",
        limitacoes=LIMITACOES, versao_conflito=None, classe=None, evidencias_relacionadas=[],
        catalogo=vinculo(ESTUDO, "id", "titulo", "amostra", "respostas_iniciais", "excluidas", "perguntas",
                         "periodo", "metodologia", "doi", "referencia", "status_validacao"),
    )


def qualificar_linha(tabela, linha):
    if tabela == ESTUDO:
        return ficha_estudo(linha)
    registro = identificador(tabela, linha["id"])
    dimensao, tipo = DIMENSOES[tabela]
    _, _, _, aplicacao, limite = TEMAS[tabela]
    origem = origem_evidencia(tabela, linha)
    limites = [limite]
    if linha["observacoes"]:
        limites.append(linha["observacoes"])
    if linha["incerteza_aproximada"] is not None:
        limites.append("A margem é editorial, sem interpretação de intervalo de confiança.")
    campos_classe = tuple(ConteudoClasse.model_fields) if dimensao == Dimensao.CLASSES else ()
    classe = ConteudoClasse(**{campo: linha[campo] for campo in campos_classe}) if campos_classe else None
    dimensoes_relacionadas = [
        tema for ids, tema in ((SENSORIAIS, Dimensao.SENSORIAIS), (PERCEPCOES, Dimensao.PERCEPCOES))
        if registro in ids
    ]
    return Evidencia(
        id=registro, dimensao=dimensao, dimensoes_relacionadas=dimensoes_relacionadas,
        categoria=linha["categoria"], variavel=linha["variavel"], resultado=descrever_resultado(linha, origem),
        valor_exato=linha["frequencia_absoluta"], valor_aproximado=linha["frequencia_aproximada"],
        unidade_original=linha["unidade"], tipo_medida=tipo, denominador=linha["denominador"],
        origem_denominador=origem.referencia_artigo if linha["denominador"] is not None else None,
        percentual_publicado=linha["percentual"], margem_editorial=linha["incerteza_aproximada"],
        estado_validacao=linha["status_validacao"], origem=origem,
        interpretacao_cientifica=INTERPRETACOES[dimensao], aplicacao_frente_c=aplicacao, limitacoes=limites,
        versao_conflito=versao_conflito(tabela, linha), classe=classe,
        catalogo=vinculo(tabela, "id", "categoria", "variavel", "descricao", *CAMPOS_NUMERICOS,
                         "status_validacao", "observacoes", "metodo_extracao", "pagina", "tabela_figura",
                         "doi", *campos_classe),
        evidencias_relacionadas=REFERENCIAS_SINTESES.get(linha["id"], []) if tabela == QUALITATIVAS else [],
    )


def qualificar(tabelas):
    return [qualificar_linha(tabela, linha) for tabela, linhas in tabelas.items() for linha in linhas]


def filtrar(evidencias, filtros: FiltrosMedida, dimensao: Dimensao | None):
    return [
        item for item in evidencias
        if (dimensao is None or dimensao == item.dimensao or dimensao in item.dimensoes_relacionadas)
        and (filtros.tipo_medida is None or filtros.tipo_medida == item.tipo_medida)
        and (filtros.estado_validacao is None or filtros.estado_validacao == item.estado_validacao)
    ]


def listar(tabelas, filtros, dimensao=None, ordem="fonte"):
    evidencias = filtrar(qualificar(tabelas), filtros, dimensao)
    if ordem != "fonte":
        sinal = -1 if ordem == "frequencia_desc" else 1
        evidencias.sort(key=lambda item: (item.valor_exato is None, sinal * (item.valor_exato or 0)))
    grupos = defaultdict(list)
    for item in evidencias:
        if item.dimensao in (Dimensao.PERFIL, Dimensao.HABITOS):
            grupos[item.categoria, item.versao_conflito].append(item.id)
    return ListaEvidencias(
        total=len(evidencias), evidencias=evidencias,
        grupos=[GrupoEvidencias(categoria=categoria, versao_conflito=versao, evidencias=ids)
                for (categoria, versao), ids in grupos.items()],
        destaques=[Destaque(evidencia_id=item.id, fundamento=DESTAQUES[item.id])
                   for item in evidencias if item.id in DESTAQUES],
    )


def estados(evidencias):
    contagem = Counter(item.estado_validacao for item in evidencias)
    return {estado: contagem[estado] for estado in Estado}


def resumir(tabelas):
    estudo, = tabelas[ESTUDO]
    evidencias = qualificar(tabelas)
    return ResumoPesquisa(
        estudo=ficha_estudo(estudo), amostra_analitica=estudo["amostra"],
        respostas_iniciais=estudo["respostas_iniciais"], excluidas=estudo["excluidas"],
        perguntas=estudo["perguntas"], periodo=estudo["periodo"], metodologia=estudo["metodologia"],
        tabelas_originais=len(tabelas), registros_originais=len(evidencias),
        por_estado=estados(evidencias),
        por_dimensao_primaria=dict(Counter(item.dimensao for item in evidencias)),
        limitacoes=LIMITACOES,
    )


def qualidade(tabelas):
    evidencias = qualificar(tabelas)
    conflitantes = [item for item in evidencias if item.estado_validacao == Estado.CONFLITANTE]
    grupos = []
    for nome, chaves, limite in (
        ("Escolaridade", ("escolaridade_texto", "escolaridade_figura"),
         "As contagens do texto e as barras da Figura 6E divergem."),
        ("Frequência de consumo", ("habitos_metodos", "habitos_resultados"),
         "Métodos e resultados apresentam distribuições diferentes de frequência declarada."),
    ):
        versoes = [
            VersaoConflito(id=chave, origem=VERSOES[chave],
                           evidencias=[item.id for item in conflitantes if item.versao_conflito == chave])
            for chave in chaves
        ]
        grupos.append(Conflito(variavel=nome, versoes=versoes, limitacao=limite))
    return Qualidade(
        total=len(evidencias), por_estado=estados(evidencias), conflitos=grupos,
        registros_conflitantes=conflitantes,
        limitacoes=[*LIMITACOES, "As versões são preservadas separadamente, sem média ou escolha automática."],
    )


def aplicacoes(tabelas):
    ids = {item for aplicacao in APLICACOES for item in aplicacao.evidencias}
    evidencias = [item for item in qualificar(tabelas) if item.id in ids]
    return AplicacoesProduto(aplicacoes=list(APLICACOES), evidencias=evidencias)


def catalogo_indicadores():
    return CatalogoIndicadores(indicadores_derivados=[
        IndicadorDerivado(
            id="qualidade_por_estado", descricao="Contagem de registros por estado editorial.",
            metodo="Contagem dos estados nas dez tabelas, incluindo a ficha do estudo.",
            catalogo=[vinculo(tabela, "id", "status_validacao") for tabela in DIMENSOES],
        ),
        IndicadorDerivado(
            id="frequencia_de_sabores", descricao="Ordenação dos dez sabores publicados.",
            metodo="Ordenação da contagem de menções original, sem conversão em percentual.",
            catalogo=[vinculo("preferencias_sabores", "variavel", "frequencia_absoluta", "unidade")],
        ),
        IndicadorDerivado(
            id="destaques_de_opcoes", descricao="Opções de ingredientes, motivações e barreiras em destaque.",
            metodo="Identificação das opções destacadas no texto e nas figuras, com contagens e unidades originais.",
            catalogo=[vinculo(tabela, "variavel", "frequencia_absoluta", "frequencia_aproximada",
                              "unidade", "tabela_figura")
                      for tabela in ("ingredientes_funcionais_preferidos", "motivacoes_consumo", "barreiras_consumo")],
        ),
        IndicadorDerivado(
            id="participacao_textual", descricao="Participação publicada das classes no corpus textual.",
            metodo="Apresentação dos percentuais originais com interpretação da unidade textual.",
            catalogo=[vinculo("classes_tematicas", "variavel", "percentual", "unidade")],
        ),
        IndicadorDerivado(
            id="versoes_conflitantes", descricao="Agrupamento de versões de escolaridade e frequência.",
            metodo="Separação por tabela, categoria e página de origem, sem recalcular valores.",
            catalogo=[vinculo(tabela, "categoria", "pagina", "status_validacao") for tabela in (PERFIL, HABITOS)],
        ),
    ])
