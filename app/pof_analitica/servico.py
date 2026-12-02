from app.pof_analitica.modelos import Metodologia, RespostaIndicadores, RespostaPerfil, RespostaQualidade
from app.services import pof

METODOLOGIA = Metodologia(fonte=pof.FONTE)
TABELAS = {"conservador": "aquisicoes", "incerto": "classificacao_incerta"}
GRUPOS = {
    "total": ("'total'", "'Total'"),
    "categoria": ("categoria", "categoria"),
    "produto": ("v9001", "produto"),
    "regiao": ("regiao", "regiao"),
    "uf": ("uf", "uf"),
    "faixa": ("faixa", "faixa"),
    "situacao": ("situacao", "situacao"),
    "forma": ("cast(v9002 as text)", "f.descricao"),
    "monetariedade": (
        "case f.monetaria when 1 then 'monetaria' when 0 then 'nao_monetaria' else 'outra' end",
        "case f.monetaria when 1 then 'Monetária' when 0 then 'Não monetária' else 'Outra' end",
    ),
    "contexto": ("contexto", "contexto"),
    "modulo": ("modulo", "modulo"),
}
DIMENSOES_DOMINIO = {"regiao", "uf", "faixa", "situacao"}
ROTULOS = {
    "uf": {codigo: rotulo for codigos in pof.UFS.values() for codigo, rotulo in codigos.items()},
    "faixa": {codigo: rotulo for codigo, rotulo, _ in pof.FAIXAS},
    "situacao": {"1": "Urbana", "2": "Rural"},
    "modulo": {"CADERNETA_COLETIVA": "Caderneta coletiva", "DESPESA_INDIVIDUAL": "Despesa individual"},
}


def escopo(filtros, recorte):
    parametros = filtros.model_dump(exclude={"recorte", "categoria", "codigo_produto", "contexto"})
    sql, args = pof.escopo(parametros, TABELAS[recorte])
    args.update(categoria=filtros.categoria, codigo_produto=filtros.codigo_produto, contexto=filtros.contexto)
    return sql + """
        , elegiveis AS (
            SELECT * FROM selecionadas
            WHERE (:codigo_produto IS NULL OR v9001=:codigo_produto)
              AND (:contexto IS NULL OR contexto=:contexto)
        ), alvo AS (
            SELECT * FROM elegiveis WHERE (:categoria IS NULL OR categoria=:categoria)
        )
    """, args


def indicadores(db, filtros, dimensao):
    sql, args = escopo(filtros, filtros.recorte)
    grupo, rotulo = GRUPOS[dimensao]
    por_dominio = dimensao in DIMENSOES_DOMINIO
    chave_denominador = dimensao if por_dominio else "'total'"
    grupos_dominio = f"GROUP BY {dimensao}" if por_dominio else ""
    parte = "round(m.valor / NULLIF((SELECT valor FROM base_participacao), 0), 8)" if dimensao == "categoria" else "NULL"
    consulta = "denominadores d LEFT JOIN medidas m USING (grupo)" if por_dominio or dimensao == "total" else (
        "medidas m CROSS JOIN denominadores d"
    )
    dados = pof.linhas(db, sql + f"""
        , base_participacao AS (
            SELECT sum(valor_mensal * peso_final) AS valor FROM elegiveis
        ), por_uc AS (
            SELECT {grupo} AS grupo, min({rotulo}) AS rotulo, {pof.CHAVE}, peso_final,
                   count(*) AS registros, sum(valor_mensal) AS valor,
                   sum(CASE WHEN f.monetaria=1 THEN valor_mensal ELSE 0 END) AS monetario,
                   sum(CASE WHEN f.monetaria=0 THEN valor_mensal ELSE 0 END) AS nao_monetario,
                   sum(CASE WHEN f.monetaria IS NULL THEN valor_mensal ELSE 0 END) AS outras
            FROM alvo JOIN formas_aquisicao f ON f.codigo=v9002
            GROUP BY 1, {pof.CHAVE}
        ), medidas AS (
            SELECT grupo, min(rotulo) AS rotulo, sum(registros) AS registros, count(*) AS ucs,
                   sum(peso_final) AS peso, sum(valor*peso_final) AS valor,
                   sum(monetario*peso_final) AS monetario, sum(nao_monetario*peso_final) AS nao_monetario,
                   sum(outras*peso_final) AS outras
            FROM por_uc GROUP BY grupo
        ), denominadores AS (
            SELECT {chave_denominador} AS grupo, count(*) AS ucs, coalesce(sum(peso_final), 0) AS peso
            FROM dominio {grupos_dominio}
        )
        SELECT coalesce(m.grupo, d.grupo) AS grupo,
               coalesce(m.rotulo, CASE WHEN d.grupo='total' THEN 'Total' ELSE d.grupo END) AS rotulo,
               coalesce(m.registros, 0) AS registros_amostrais,
               coalesce(m.ucs, 0) AS ucs_distintas_com_registro, d.ucs AS ucs_amostrais_dominio,
               round(d.peso, 6) AS ucs_ponderadas_dominio, round(coalesce(m.peso, 0), 6) AS ucs_ponderadas_com_registro,
               round(coalesce(m.peso, 0) / NULLIF(d.peso, 0), 8) AS proporcao_ponderada_ucs_com_registro,
               round(coalesce(m.valor, 0), 2) AS valor_mensal_expandido_rs,
               round(coalesce(m.monetario, 0), 2) AS valor_monetario_mensal_expandido_rs,
               round(coalesce(m.nao_monetario, 0), 2) AS valor_nao_monetario_mensal_expandido_rs,
               round(coalesce(m.outras, 0), 2) AS valor_outras_formas_mensal_expandido_rs,
               round(coalesce(m.valor, 0) / NULLIF(d.peso, 0), 2) AS valor_medio_mensal_aquisicao_por_uc_rs,
               round(coalesce(m.monetario, 0) / NULLIF(d.peso, 0), 2) AS desembolso_medio_mensal_por_uc_rs,
               {parte} AS participacao_categoria_no_valor
        FROM {consulta}
        ORDER BY coalesce(m.valor, 0) DESC, coalesce(m.grupo, d.grupo)
    """, args)
    rotulos = ROTULOS.get(dimensao, {})
    for linha in dados:
        linha["rotulo"] = rotulos.get(linha["grupo"], linha["rotulo"])
    return RespostaIndicadores(recorte=filtros.recorte, dimensao=dimensao, filtros=filtros,
                               metodologia=METODOLOGIA, dados=dados)


# seq_pai explica a relação com o item agregado quando presente. As linhas sem
# vínculo não têm um marcador independente que permita quantificar aplicabilidade.
CAMPOS_QUALIDADE = {
    "valor_corrente_centavos": None,
    "valor_deflacionado_centavos": "count(*)",
    "deflator": None,
    "imputado": "count(*)",
    "cod_informante": "count(*) FILTER (WHERE modulo='DESPESA_INDIVIDUAL')",
    "seq_pai": None,
    "ultimo_mes": "0",
    "numero_meses": "0",
    "subgrupo_ibge": None,
}


def qualidade_recorte(db, filtros, recorte):
    sql, args = escopo(filtros, recorte)
    contagens = ["""
        count(*) AS registros,
        count(*) FILTER (WHERE estado_valor_corrente='informado') AS valores_correntes_informados,
        count(*) FILTER (WHERE estado_valor_corrente='ausente') AS valores_correntes_ausentes,
        count(*) FILTER (WHERE estado_valor_corrente='ignorado') AS valores_correntes_ignorados,
        count(*) FILTER (WHERE imputado=1) AS valores_imputados,
        count(valor_deflacionado_centavos) AS valores_deflacionados_preenchidos
    """]
    for campo, aplicabilidade in CAMPOS_QUALIDADE.items():
        vazio = f"typeof({campo})='text' AND trim({campo}, char(9,10,11,12,13,32,160))=''"
        contagens.extend((
            f"count(*) FILTER (WHERE {campo} IS NULL) AS {campo}_nulos",
            f"count(*) FILTER (WHERE {vazio}) AS {campo}_vazios",
            f"{aplicabilidade or 'NULL'} AS {campo}_aplicaveis",
        ))
    linha, = pof.linhas(db, sql + " SELECT " + ", ".join(contagens)
                        + " FROM alvo JOIN produtos USING (v9001)", args)
    campos = []
    for campo in CAMPOS_QUALIDADE:
        nulos = linha.pop(f"{campo}_nulos")
        vazios = linha.pop(f"{campo}_vazios")
        campos.append({"campo": campo, "preenchidos": linha["registros"] - nulos - vazios,
                       "nulos": nulos, "textos_vazios": vazios,
                       "registros_aplicaveis": linha.pop(f"{campo}_aplicaveis")})
    return {"recorte": recorte, "campos": campos, **linha}


def qualidade(db, filtros):
    sql, args = escopo(filtros, filtros.recorte)
    renda, = pof.linhas(db, sql + """
        SELECT count(*) AS ucs_amostrais_dominio,
               count(*) FILTER (WHERE renda_centavos IS NULL) AS ucs_com_renda_ausente,
               count(*) FILTER (WHERE renda_centavos=0) AS ucs_com_renda_zero,
               count(*) FILTER (WHERE renda_centavos<0) AS ucs_com_renda_negativa
        FROM dominio
    """, args)
    return RespostaQualidade(filtros=filtros, metodologia=METODOLOGIA, renda_no_dominio=renda,
                             recortes=[qualidade_recorte(db, filtros, recorte) for recorte in TABELAS])


def perfil(db, filtros):
    sql, args = escopo(filtros, filtros.recorte)
    composicao = pof.linhas(db, sql + f"""
        , com_registro AS (SELECT DISTINCT {pof.CHAVE}, 1 AS presente FROM alvo),
        moradores_por_uc AS (
            SELECT {pof.CHAVE}, count(*) AS moradores, count(idade) AS idades,
                   count(*) FILTER (WHERE idade < 18) AS menores
            FROM moradores JOIN dominio USING ({pof.CHAVE}) GROUP BY {pof.CHAVE}
        ), ucs AS (
            SELECT p.moradores, p.idades, p.menores, c.presente
            FROM dominio LEFT JOIN moradores_por_uc p USING ({pof.CHAVE})
                         LEFT JOIN com_registro c USING ({pof.CHAVE})
        ), grupos(grupo) AS (VALUES ('dominio'), ('com_registro'))
        SELECT grupo, count(ucs.rowid_aux) AS ucs,
               count(moradores) AS ucs_com_moradores_vinculados,
               coalesce(sum(moradores), 0) AS moradores_vinculados,
               round(avg(moradores), 4) AS media_amostral_moradores_por_uc_vinculada,
               count(*) FILTER (WHERE idades=moradores) AS ucs_com_idades_completas,
               count(*) FILTER (WHERE idades=moradores AND menores>0) AS ucs_com_idades_completas_e_menores,
               round(1.0 * count(*) FILTER (WHERE idades=moradores AND menores>0)
                    / NULLIF(count(*) FILTER (WHERE idades=moradores), 0), 8)
                    AS proporcao_amostral_ucs_com_menores_entre_idades_completas
        FROM grupos LEFT JOIN (SELECT *, 1 AS rowid_aux FROM ucs) ucs
                    ON grupo='dominio' OR presente=1
        GROUP BY grupo ORDER BY grupo DESC
    """, args)
    return RespostaPerfil(
        indicadores_por_faixa=indicadores(db, filtros, "faixa"), composicao_amostral=composicao,
        interpretacao=("Descrição amostral das UCs do domínio e daquelas com registro. "
                       "Cada morador é contado na UC uma vez e a proporção usa apenas UCs com idades completas. "
                       "O vínculo não identifica quem adquiriu ou ingeriu o produto."),
    )
