"""Gera a candidata v4 a partir de uma v3 preservada."""

import argparse
import csv
import shutil
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

from scripts.continuar_evidencias import (
    BANCO as BANCO_V3, DATAVERSE, SAIDA as V3, ler_manifesto, preservar,
)
from scripts.evidencias_v4 import estudos, mercado
from scripts.expandir_evidencias import (
    ATIVO, COMERCIAL, RAIZ, Curadoria, csv_resultado, exportar,
    inventario, json_salvar, leitura, validar,
)
from scripts.snapshots import calcular_sha256

SAIDA = V3.with_name("v4_candidata")
CURADORIA = Path(__file__).with_name("evidencias_v4")
BANCO = "evidencias_cientificas_v4_candidata.db"
PLANILHA = "evidencias_cientificas_v4_candidata.xlsx"
TABELAS_EXPORTAVEIS = ("ofertas_varejo_detalhadas", "indicadores_mercado", "auditoria_microfontes",
                     "protocolo_hipoteses", "fundamentos_hipoteses", "estimativas_pof")


def fonte(db, url, codigo, tipo, acesso, *, licenca=None, sha=None):
    db.execute("""INSERT INTO fontes_dados(estudo,codigo,url,tipo,licenca,sha256,acesso)
                  VALUES (NULL,?,?,?,?,?,?) ON CONFLICT(url) DO NOTHING""",
               (codigo,url,tipo,licenca,sha,acesso))


def importar_estudos(db):
    curadorias = {}
    for chave,doi,titulo,autores,ano,revista,url,pais,n,metodo,alcance,licenca in estudos.ESTUDOS:
        cur = db.execute("""INSERT INTO estudos_cientificos
            (doi,fonte,titulo,autores,ano,revista,metodologia,status_validacao,reutilizacao,microdados)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (doi,url,titulo,autores,ano,revista,metodo,alcance,licenca,"Sem arquivo individual verificado"))
        c = curadorias[chave] = Curadoria(db,cur.lastrowid)
        c.fonte("artigo",url,"Artigo científico",licenca,acesso=alcance)
        c.amostra("principal","Amostra da etapa descrita no método","pessoa",n,alcance,pais=pais)
        c.etapa("principal","principal",metodo,alcance)
    for chave,categoria,variavel,valor,unidade,estatistica,origem,denominador in estudos.NUMEROS:
        curadorias[chave].resultado("principal",categoria,variavel,valor,unidade,origem,
                                   estatistica=estatistica,denominador=denominador)
    for chave,categoria,sintese,origem in estudos.ACHADOS:
        curadorias[chave].achado("principal",categoria,sintese,origem)
    estudos.complementar(curadorias)
    return {chave:c.estudo for chave,c in curadorias.items()}


def importar_mercado(db):
    with (CURADORIA/"ofertas.csv").open(encoding="utf-8",newline="") as f:
        ofertas = list(csv.DictReader(f))
    if not 0 < len(ofertas) <= 100:
        raise ValueError("O piloto precisa conter de 1 a 100 ofertas verificadas")
    for r in ofertas:
        if (r["unidade"] not in ("g","ml") or float(r["preco"])<=0 or r["data"]!=mercado.DATA
            or r["disponibilidade"]!="seletor de quantidade habilitado com limite positivo"):
            raise ValueError(f"Oferta fora do protocolo: {r['sku']}")
        pagina = r["pagina_coleta"]
        fonte(db,pagina,"varejo-"+r["sha256_pagina"][:8],"Página pública de varejo","Preço e disponibilidade apresentados na página",
              sha=r["sha256_pagina"])
        ident = db.execute("""INSERT INTO observacoes_comerciais
            (fonte,produto,data_observacao,praca,canal,preco,moeda,quantidade,unidade,origem)
            VALUES (?,?,?,?,?,?,'BRL',?,?,?)""",
            (pagina,r["nome"],r["data"],r["localizacao"],r["canal"],
             float(r["preco"]),float(r["quantidade"]),r["unidade"],"SKU "+r["sku"]+"; preço exibido no cartão")).lastrowid
        db.execute("INSERT INTO ofertas_varejo VALUES (?,?,?,?,?,?,?,?,?)",
                   (ident,r["sku"],r["estabelecimento"],r["marca"],r["categoria"],r["sabor"],r["disponibilidade"],
                    r["alegacao_documentada"] or None,r["url"]))
    for i,(instituicao,tipo,periodo,metodo,indicador,valor,unidade,url,origem,limite) in enumerate(mercado.INDICADORES,1):
        fonte(db,url,f"mercado-{i}",tipo,"Consulta pública; extração factual")
        db.execute("""INSERT INTO indicadores_mercado
            (instituicao,tipo,periodo,data_consulta,abrangencia,metodo,indicador,valor,unidade,fonte,origem,limite)
            VALUES (?,?,?,?,'Brasil',?,?,?,?,?,?,?)""",
                   (instituicao,tipo,periodo,mercado.DATA,metodo,indicador,valor,unidade,url,origem,limite))
    return ofertas[0]["pagina_coleta"]


def importar_microfontes(db):
    for i,(titulo,url,repositorio,condicoes,disponibilidade,decisao) in enumerate(mercado.MICROFONTES,1):
        fonte(db,url,f"microfonte-{i}","Catálogo de microdados","Consulta pública da ficha",licenca=condicoes)
        db.execute("""INSERT INTO auditoria_microfontes
            (fonte,titulo,repositorio,condicoes,disponibilidade,decisao) VALUES (?,?,?,?,?,?)""",
            (url,titulo,repositorio,condicoes,disponibilidade,decisao))


def importar_hipoteses(db, ids, varejo):
    for enunciado,alvo,teste,favoravel,contraponto in mercado.HIPOTESES:
        h = db.execute("""INSERT INTO hipoteses_pesquisa(enunciado,populacao_alvo,status)
                        VALUES (?,?,'a testar')""",(enunciado,alvo)).lastrowid
        db.execute("INSERT INTO protocolo_hipoteses VALUES (?,?)",(h,teste))
        for papel,(tipo,chave,descricao) in (("favorável",favoravel),("limitação ou divergência",contraponto)):
            estudo = None
            url = None
            if tipo=="novo":
                estudo = ids[chave]
            elif tipo=="doi":
                estudo, = db.execute("SELECT id FROM estudos_cientificos WHERE lower(doi)=lower(?)",(chave,)).fetchone()
            elif tipo=="estudo":
                estudo = chave
            else:
                url = varejo
            db.execute("""INSERT INTO fundamentos_hipoteses(hipotese,papel,estudo,fonte,descricao)
                          VALUES (?,?,?,?,?)""",(h,papel,estudo,url,descricao))


def carregar(db):
    db.executescript((CURADORIA/"esquema.sql").read_text(encoding="utf-8"))
    ids = importar_estudos(db)
    varejo = importar_mercado(db)
    importar_microfontes(db)
    importar_hipoteses(db,ids,varejo)
    return ids


def montar(saida=SAIDA, *, anterior=V3):
    saida = saida.resolve()
    if saida.exists():
        raise FileExistsError(f"Use um diretório novo: {saida}")
    manifesto = ler_manifesto(anterior)
    refs = {p:calcular_sha256(p) for p in (ATIVO,COMERCIAL,anterior/BANCO_V3)}
    saida.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cientifica-v4-",dir=saida.parent) as temporario:
        pasta = Path(temporario)/saida.name
        pasta.mkdir()
        with closing(leitura(anterior/BANCO_V3)) as origem, closing(sqlite3.connect(pasta/BANCO)) as db:
            origem.backup(db)
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                ids = carregar(db)
                with closing(leitura(ATIVO)) as ativo:
                    validar(db,ativo)
                preservar(db,origem)
            for nome in ("mapa_pof.csv","pof_consumo.csv","pof_caderneta.csv","pof_relatorio.json","revisao_conflitos_v2.csv"):
                shutil.copyfile(anterior/nome,pasta/nome)
            todos = {}
            for pasta_origem in (V3.with_name("v2_candidata"),anterior):
                todos.update(ler_manifesto(pasta_origem)["estudos_adicionados"])
            todos.update(ids)
            exportar(db,pasta,todos,nome_planilha=PLANILHA,visoes=("ofertas_varejo_detalhadas",))
            for tabela in TABELAS_EXPORTAVEIS:
                csv_resultado(pasta/"csv"/(tabela+".csv"),db.execute(f'SELECT * FROM "{tabela}"'))
            antes,depois = inventario(origem),inventario(db)
            json_salvar(pasta,"comparacao.json",{"v3":antes,"v4":depois,"total_v3":sum(antes.values()),
                "total_v4":sum(depois.values()),"novas_linhas":sum(depois.values())-sum(antes.values())})
            indicadores = {chave:{
                tabela:dict(db.execute(f"SELECT categoria,count(*) FROM {tabela} WHERE estudo=? GROUP BY categoria",(ident,)))
                for tabela in ("resultados_agregados","achados_qualitativos")
            } for chave,ident in ids.items()}
            fontes = [dict(zip(("estudo","codigo","url","tipo","licenca","sha256","acesso"),r,strict=True))
                      for r in db.execute("SELECT * FROM fontes_dados ORDER BY estudo,codigo")]
            json_salvar(pasta,"qualidade.json",{"novos_por_estudo":indicadores,
                "ofertas_por_categoria":dict(db.execute("SELECT categoria,count(*) FROM ofertas_varejo GROUP BY categoria")),
                "preco_por_100g_disponivel":db.execute("SELECT count(preco_por_100g) FROM ofertas_varejo_detalhadas").fetchone()[0],
                "tipos_indicadores":dict(db.execute("SELECT tipo,count(*) FROM indicadores_mercado GROUP BY tipo")),
                "novas_respostas_individuais":0,"integridade":"ok","violacoes_fk":0})
        for nome in ("expansao-evidencias-v4.md","dicionario-evidencias-v4.md"):
            shutil.copyfile(RAIZ/"docs"/nome,pasta/nome)
        if any(calcular_sha256(p)!=h for p,h in refs.items()):
            raise RuntimeError("Referência alterada durante a geração")
        json_salvar(pasta,"manifesto.json",{"versao":"4 candidata","ativada":False,"estudos_adicionados":ids,
             "referencias_sha256":{p.name:h for p,h in refs.items()},
             "auditoria_mendeley":{"doi":"10.17632/dp2jxb5gww.1","sha256_rar":"00245fc40114049db8f9ab4c0e458e4fba389abc385326c650faeab80e262f3c","incorporada":False},
             "fontes":fontes,"arquivos_sha256":{p.relative_to(pasta).as_posix():calcular_sha256(p)
                              for p in sorted(pasta.rglob("*")) if p.is_file()}})
        pasta.rename(saida)
    return saida


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida",type=Path,default=SAIDA)
    print(montar(parser.parse_args().saida))
