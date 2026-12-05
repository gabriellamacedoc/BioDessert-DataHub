from app.amazon import repositorio

LIMITACOES = [
    "Recorte histórico de avaliações do marketplace. Os preços anunciados estão em USD.",
    "A amostra não representa necessariamente consumidores brasileiros.",
    "A polaridade é predominantemente automatizada e depende do referente e do contexto.",
    "Alegações comerciais não comprovam funcionalidade. Relatos de benefício não comprovam eficácia clínica.",
    "Avaliações comerciais não equivalem a testes sensoriais controlados.",
    "As evidências contextuais da etapa 5 são contabilizadas separadamente das evidências lexicais históricas.",
]


def registros(db, consulta, valores=()):
    return [dict(r) for r in db.execute(consulta, valores)]


def pagina(db, filtros, consulta, valores, ordem, denominador):
    total = db.execute(f"SELECT count(*) FROM ({consulta})", valores).fetchone()[0]
    dados = registros(db, f"{consulta} ORDER BY {ordem} LIMIT ? OFFSET ?",
                      [*valores, filtros.limite, filtros.offset])
    return dict(total=total, limite=filtros.limite, offset=filtros.offset, dados=dados, denominador=denominador)


def condicoes(campos, filtros):
    pares = [(coluna, getattr(filtros, filtro)) for coluna, filtro in campos.items()
             if getattr(filtros, filtro) is not None]
    return ["%s=?" % coluna for coluna, _ in pares], [valor for _, valor in pares]


def onde(partes):
    return " WHERE " + " AND ".join(partes) if partes else ""


def resumo(db):
    indicadores = dict(db.execute("""
        SELECT 'familias',count(*) FROM familia
        UNION ALL SELECT 'produtos_revisados',count(*) FROM revisao_produto
        UNION ALL SELECT 'referencias_diretas',count(*) FROM classificacao_produto WHERE estado='direto'
        UNION ALL SELECT 'referencias_com_alegacoes',count(*) FROM classificacao_produto
                   WHERE estado='direto' AND alegacao='alegacao_comercial'
        UNION ALL SELECT 'avaliacoes',count(*) FROM avaliacao
        UNION ALL SELECT 'avaliacoes_elegiveis',coalesce(sum(elegivel_texto),0) FROM avaliacao
        UNION ALL SELECT 'avaliacoes_duplicadas',count(*) FROM avaliacao WHERE duplicata_exata=1
        UNION ALL SELECT 'variantes',count(DISTINCT asin) FROM variante
        UNION ALL SELECT 'avaliacoes_revisadas',count(DISTINCT avaliacao_id) FROM revisao_avaliacao
        UNION ALL SELECT 'evidencias_etapa5',count(*) FROM evidencia WHERE versao='contextual_e5'
        UNION ALL SELECT 'avaliacao_atributo',count(*) FROM percepcao WHERE versao='contextual_e5'
    """))
    objetos = repositorio.objetos(db)
    opcoes = {}
    for chave, sql in {
        "categorias_produtos": "SELECT DISTINCT rotulo FROM tipo_produto ORDER BY rotulo",
        "categorias_avaliacoes": "SELECT DISTINCT categoria FROM perfil_avaliacoes ORDER BY categoria",
        "estados": "SELECT DISTINCT estado FROM classificacao_produto ORDER BY estado",
        "coortes": "SELECT DISTINCT coorte FROM perfil_avaliacoes ORDER BY coorte",
        "atributos": "SELECT codigo FROM tema WHERE atributo_polaridade=1 ORDER BY codigo",
        "polaridades": "SELECT DISTINCT polaridade FROM percepcao ORDER BY polaridade",
        "grupos_comerciais": "SELECT codigo FROM grupo_comercial ORDER BY codigo",
        "tipos_experiencia": "SELECT DISTINCT tipo FROM item_experiencia ORDER BY tipo",
    }.items():
        opcoes[chave] = [linha[0] for linha in db.execute(sql)]
    return dict(fonte=repositorio.REFERENCIA, indicadores=indicadores, opcoes=opcoes,
                inventario=dict(tabelas_fisicas=list(objetos.values()).count("table"),
                                visoes=list(objetos.values()).count("view"),
                                campos=db.execute("SELECT count(*) FROM dicionario_dados").fetchone()[0]))


def metodologia(db):
    inicio, fim = db.execute("SELECT min(data_utc),max(data_utc) FROM avaliacao").fetchone()
    return dict(referencia=repositorio.REFERENCIA, periodo_inicio=inicio, periodo_fim=fim,
                limitacoes=LIMITACOES + ["Uso restrito ao modo local. A autorização de redistribuição não foi confirmada."],
                versoes=registros(db, "SELECT codigo,etapa,natureza,descricao FROM versao ORDER BY etapa,codigo"))


def filtros_produto(filtros):
    partes, valores = condicoes({"p.estado": "estado", "p.parent_asin": "parent_asin"}, filtros)
    if filtros.categoria is not None:
        partes.append("EXISTS (SELECT 1 FROM tipo_produto x WHERE x.parent_asin=p.parent_asin AND x.rotulo=?)")
        valores.append(filtros.categoria)
    return partes, valores


def produtos(db, filtros):
    grupo = filtros.agrupar == "categoria"
    partes, valores = filtros_produto(filtros)
    if grupo:
        sql = f"""WITH dominio AS (
            SELECT p.parent_asin,p.estado FROM classificacao_produto p{onde(partes)}
        )
        SELECT t.rotulo AS categoria,p.estado,count(*) AS familias_n,
               (SELECT count(*) FROM dominio) AS denominador_n
        FROM tipo_produto t JOIN dominio p USING(parent_asin)
        {"WHERE t.rotulo=?" if filtros.categoria is not None else ""}
        GROUP BY t.rotulo,p.estado"""
        parametros = valores + ([filtros.categoria] if filtros.categoria is not None else [])
        return pagina(db, filtros, sql, parametros, "familias_n DESC,categoria,estado",
                      "Base: famílias distintas no recorte de curadoria, incluindo famílias sem rótulo "
                      "quando não há filtro de categoria. Uma família pode ocorrer em várias categorias.")
    sql = ("""SELECT p.parent_asin,f.titulo,f.loja,p.estado,p.base,p.alegacao,p.confianca,
                     (SELECT group_concat(rotulo, ' | ') FROM
                       (SELECT rotulo FROM tipo_produto WHERE parent_asin=p.parent_asin ORDER BY posicao)) AS categoria
              FROM classificacao_produto p JOIN familia f USING(parent_asin)""" + onde(partes))
    return pagina(db, filtros, sql, valores, "parent_asin", "Famílias que correspondem aos filtros.")


def caracteristicas(db, filtros):
    partes, valores = filtros_produto(filtros)
    outros, params = condicoes({"g.natureza": "tipo", "f.grupo": "grupo", "f.natureza": "natureza"}, filtros)
    sql = """SELECT p.parent_asin,f.grupo,g.natureza AS tipo,f.natureza,f.campo_origem,
                    f.valor_json,f.trecho,p.estado,f.fato_id
             FROM fato_comercial f JOIN classificacao_produto p USING(parent_asin)
             JOIN grupo_comercial g ON g.codigo=f.grupo""" + onde(partes + outros)
    return pagina(db, filtros, sql, valores + params, "parent_asin,fato_id",
                  "Fatos comerciais, possivelmente múltiplos por família. Alegações são informações dos anúncios.")


def dominio(filtros):
    partes, valores = condicoes({"p.categoria": "categoria", "p.coorte": "coorte",
                                "a.parent_asin": "parent_asin", "a.asin": "asin"}, filtros)
    if filtros.revisao:
        operador = "" if filtros.revisao == "revisada" else "NOT "
        partes.append(f"{operador}EXISTS (SELECT 1 FROM revisao_avaliacao r WHERE r.avaliacao_id=a.avaliacao_id)")
    return ("SELECT a.*,p.categoria FROM avaliacao a JOIN perfil_avaliacoes p USING(parent_asin)"
            + onde(partes)), valores


def avaliacoes(db, filtros):
    selecao, valores = dominio(filtros)
    grupo = {"nota": "nota", "familia": "parent_asin", "variante": "asin",
             "ano": "substr(data_utc,1,4)"}[filtros.agrupar]
    nota = " WHERE nota=?" if filtros.nota is not None else ""
    sql = f"""WITH dominio AS ({selecao})
        SELECT coalesce(CAST({grupo} AS TEXT),'Indisponível') AS grupo,
               count(*) AS avaliacoes_n,sum(elegivel_texto) AS elegiveis_n,
               sum(duplicata_exata) AS duplicadas_n,
               (SELECT count(*) FROM dominio) AS denominador_n
        FROM dominio{nota} GROUP BY {grupo}"""
    return pagina(db, filtros, sql, valores + ([filtros.nota] if nota else []), "grupo",
                  "Todas as avaliações no domínio, antes do filtro de nota, inclusive duplicatas marcadas.")


def percepcoes(db, filtros):
    selecao, valores = dominio(filtros)
    polaridade = "s.polaridade_produto_provavel" if filtros.universo == "produto_provavel" else "s.polaridade"
    partes, params = condicoes({"s.atributo": "atributo", polaridade: "polaridade"}, filtros)
    sql = f"""WITH dominio AS ({selecao})
        SELECT d.categoria,s.atributo,{polaridade} AS polaridade,count(*) AS avaliacoes_n,
               (SELECT count(*) FROM dominio x WHERE x.elegivel_texto=1 AND x.categoria=d.categoria) AS denominador_n
        FROM percepcao s JOIN dominio d USING(avaliacao_id)
        WHERE d.elegivel_texto=1 AND s.versao='contextual_e5' AND {polaridade} IS NOT NULL
        {''.join(' AND '+parte for parte in partes)}
        GROUP BY d.categoria,s.atributo,{polaridade}"""
    return pagina(db, filtros, sql, valores + params, "categoria,atributo,polaridade",
                  "Avaliações elegíveis da categoria no domínio, antes dos filtros de atributo e polaridade. "
                  "A polaridade é automatizada. " + (
                      "Atribuição provável ao produto." if filtros.universo == "produto_provavel"
                      else "Todas as atribuições, inclusive contextos externos ao produto."))


def experiencias(db, filtros):
    selecao, valores = dominio(filtros)
    tipo = " AND i.tipo=?" if filtros.tipo is not None else ""
    sql = f"""WITH dominio AS ({selecao})
        SELECT i.tipo,d.categoria,count(DISTINCT d.avaliacao_id) AS avaliacoes_n,
               (SELECT count(*) FROM dominio x WHERE x.elegivel_texto=1 AND x.categoria=d.categoria) AS denominador_n
        FROM item_experiencia i JOIN dominio d USING(avaliacao_id)
        WHERE d.elegivel_texto=1 AND i.versao='contextual_e5'{tipo}
        GROUP BY i.tipo,d.categoria"""
    return pagina(db, filtros, sql, valores + ([filtros.tipo] if tipo else []), "tipo,categoria",
                  "Avaliações elegíveis da categoria. Candidatos automatizados, contados uma vez por avaliação e tipo.")


def beneficios(db, filtros):
    selecao, valores = dominio(filtros)
    sql = f"""WITH dominio AS ({selecao}), casos AS (
            SELECT d.categoria,b.tipo_relato,b.validade_clinica,d.avaliacao_id
            FROM beneficio_percebido b JOIN dominio d USING(avaliacao_id)
        )
        SELECT c.categoria,c.tipo_relato,c.validade_clinica,count(DISTINCT c.avaliacao_id) AS avaliacoes_n,
               (SELECT count(DISTINCT x.avaliacao_id) FROM casos x WHERE x.categoria=c.categoria) AS denominador_n
        FROM casos c GROUP BY c.categoria,c.tipo_relato,c.validade_clinica"""
    return pagina(db, filtros, sql, valores, "categoria,tipo_relato",
                  "Base: avaliações com candidatos adjudicados na categoria e no recorte selecionado. "
                  "A contagem não estima prevalência nem eficácia clínica.")


def qualidade(db, filtros):
    parametros = [filtros.tema] if filtros.tema is not None else []
    if filtros.secao == "auditoria_polaridade":
        sql = f"""WITH dominio AS (
            SELECT atributo,resultado FROM auditoria_polaridade{onde(["atributo=?"] if parametros else [])}
        )
        SELECT d.atributo,d.resultado,count(*) AS avaliacoes_n,
               (SELECT count(*) FROM dominio x WHERE x.atributo=d.atributo) AS denominador_n
        FROM dominio d GROUP BY d.atributo,d.resultado"""
        ordem = "atributo,resultado"
        denominador = "Decisões de auditoria por atributo na amostra de polaridade revisada."
    elif filtros.secao == "metricas":
        sql = "SELECT * FROM metrica_tema" + onde(["tema=?"] if parametros else [])
        ordem = "versao_teste,metodo,tema"
        denominador = ("Amostra de validação por versão, método e tema. Precisão: positivos previstos. "
                       "Revocação: positivos de referência. As decisões podem abranger vários temas por avaliação.")
    else:
        sql = "SELECT * FROM v_qualidade_cobertura" + onde(["indicador=?"] if parametros else [])
        ordem = "arquivo,linha"
        denominador = "Indicadores de cobertura por arquivo e etapa. A base consta na ficha de origem quando disponível."
    return {**pagina(db, filtros, sql, parametros, ordem, denominador), "secao": filtros.secao}


def dicionario(db, filtros):
    partes, valores = condicoes({"d.relacao": "relacao", "s.type": "objeto"}, filtros)
    sql = ("SELECT d.*,s.type AS objeto FROM dicionario_dados d "
           "JOIN sqlite_schema s ON s.name=d.relacao AND s.type IN ('table','view')" + onde(partes))
    return pagina(db, filtros, sql, valores, "relacao,variavel",
                  "Pares relação–campo no dicionário homologado. Cobertura de valores não nulos.")
