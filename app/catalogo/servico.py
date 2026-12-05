import sqlite3
from collections import Counter
from contextlib import closing
from itertools import batched as blocos
from typing import Literal

from fastapi import HTTPException

from app.amazon import repositorio as repositorio_amazon
from app.catalogo import amazon, fcq, freire, kowalska, pof as catalogo_pof
from app.catalogo.modelos import (
    Base, CategoriaAusencia, FiltrosCatalogo, RespostaCatalogo, ResumoCatalogo, Variavel,
)
from app.configuracao import Modo
from app.fcq import repositorio as repositorio_fcq
from app.kowalska import repositorio
from app.services import evidencias, pof

TABELAS = {Base.POF: catalogo_pof.TABELAS, Base.FREIRE: freire.TABELAS}
FONTES = {Base.POF: pof.FONTE, Base.FREIRE: evidencias.FONTE, Base.KOWALSKA: repositorio.REFERENCIA,
          Base.FCQ: repositorio_fcq.REFERENCIA, Base.AMAZON: repositorio_amazon.REFERENCIA}
TIPOS = {"TEXT", "INTEGER", "REAL"}


def agregar_tabela(db, base, tabela, campos, tipos=None):
    # Os identificadores vêm exclusivamente dos catálogos estáticos.
    esquema = {linha[1]: linha[2] for linha in db.execute(f'PRAGMA table_info("{tabela}")')}
    if tipos is not None:
        esquema = {nome: tipos[nome] for nome, tipo in esquema.items()}
    medidas = ["count(*)"]
    for campo in campos:
        nome = campo.nome_tecnico
        tipo = esquema.get(nome)
        if tipo not in TIPOS:
            raise sqlite3.DatabaseError("Coluna do catálogo ausente ou com tipo incompatível.")
        coluna = f'"{nome}"'
        vazio = f"typeof({coluna}) = 'text' AND trim({coluna}, char(9,10,11,12,13,32,160)) = ''"
        medidas.extend((
            f"count(CASE WHEN {coluna} IS NULL THEN 1 END)",
            f"count(CASE WHEN {vazio} THEN 1 END)",
            f"count(DISTINCT CASE WHEN NOT ({vazio}) THEN {coluna} END)",
            f"count(CASE WHEN typeof({coluna}) IN ('integer','real') AND {coluna} = 0 THEN 1 END)",
        ))
    total, *contagens = db.execute(f'SELECT {", ".join(medidas)} FROM "{tabela}"').fetchone()
    acesso: Literal["local", "agregado_publico"] = "agregado_publico" if base == Base.FREIRE else "local"
    for campo, (nulos, vazios, distintos, zeros) in zip(campos, blocos(contagens, 4, strict=True), strict=True):
        ausentes = nulos + vazios
        preenchidos = total - ausentes
        dados = campo.model_dump()
        if ausentes:
            dados["motivo_ausencia"] = campo.motivo_ausencia or "Causa não determinada no acervo."
            dados["categorias_ausencia"] = campo.categorias_ausencia or (
                CategoriaAusencia.NAO_DETERMINADO,
            )
        else:
            dados["motivo_ausencia"] = None
            dados["categorias_ausencia"] = ()
        yield Variavel(
            **dados, base=base, tabela=tabela, fonte=FONTES[base], tipo=esquema[campo.nome_tecnico],
            nivel_acesso=acesso, total=total, preenchidos=preenchidos, ausentes=ausentes,
            percentual_preenchimento=round(100 * preenchidos / total, 2) if total else None,
            distintos=distintos, nulos=nulos, textos_vazios=vazios, zeros_numericos=zeros,
        )


def selecionar_tabelas(tabelas, filtros):
    for tabela, campos in tabelas.items():
        if filtros.tabela is not None and tabela != filtros.tabela:
            continue
        selecionados = [
            campo for campo in campos
            if (filtros.dimensao is None or campo.dimensao == filtros.dimensao)
            and (filtros.prioridade is None or campo.prioridade == filtros.prioridade)
        ]
        if selecionados:
            yield tabela, selecionados


def ler_campos(db, base, tabelas):
    if not db.in_transaction:
        db.execute("BEGIN")
    return [
        variavel for tabela, campos in tabelas
        for variavel in agregar_tabela(db, base, tabela, campos)
    ]


def consultar_catalogo(modo: Modo, filtros: FiltrosCatalogo) -> RespostaCatalogo:
    variaveis = []
    if modo == "local" and filtros.base in (None, Base.POF):
        tabelas = list(selecionar_tabelas(TABELAS[Base.POF], filtros))
        if tabelas:
            with pof.conectar() as db:
                variaveis.extend(ler_campos(db, Base.POF, tabelas))
    if filtros.base in (None, Base.FREIRE):
        tabelas = list(selecionar_tabelas(TABELAS[Base.FREIRE], filtros))
        if tabelas:
            try:
                with closing(sqlite3.connect(evidencias.BANCO.as_uri() + "?mode=ro", uri=True)) as db:
                    variaveis.extend(ler_campos(db, Base.FREIRE, tabelas))
            except (sqlite3.Error, OSError) as erro:
                raise HTTPException(503, "Catálogo de Freire indisponível.") from erro
    if modo == "local" and filtros.base in (None, Base.KOWALSKA):
        try:
            with repositorio.conectar() as db:
                tabelas = selecionar_tabelas(kowalska.tabelas(db), filtros)
                variaveis.extend(ler_campos(db, Base.KOWALSKA, tabelas))
        except HTTPException as erro:
            if erro.status_code != 503 or filtros.base == Base.KOWALSKA:
                raise
    if modo == "local" and filtros.base in (None, Base.FCQ):
        try:
            with repositorio_fcq.conectar() as db:
                grupos, tipos = fcq.tabelas(db)
                campos_fcq = [campo for tabela, campos in selecionar_tabelas(grupos, filtros)
                              for campo in agregar_tabela(db, Base.FCQ, tabela, campos, tipos[tabela])]
                variaveis.extend(campos_fcq)
        except HTTPException as erro:
            if erro.status_code != 503 or filtros.base == Base.FCQ:
                raise
    visoes_amazon = set()
    if modo == "local" and filtros.base in (None, Base.AMAZON):
        try:
            with repositorio_amazon.conectar() as db:
                grupos, tipos, visoes_amazon = amazon.tabelas(db)
                variaveis.extend([
                    campo for tabela, campos in selecionar_tabelas(grupos, filtros)
                    for campo in agregar_tabela(db, Base.AMAZON, tabela, campos, tipos[tabela])
                ])
        except HTTPException as erro:
            if erro.status_code != 503 or filtros.base == Base.AMAZON:
                raise
    relacoes = {(v.base, v.tabela) for v in variaveis}
    visoes = sum((base == Base.FCQ and nome.startswith("v_fcq_")) or
                 (base == Base.AMAZON and nome in visoes_amazon) for base, nome in relacoes)
    distinguir = any(v.base in (Base.FCQ, Base.AMAZON) for v in variaveis)
    return RespostaCatalogo(
        variaveis=variaveis,
        resumo=ResumoCatalogo(
            tabelas=len(relacoes), tabelas_fisicas=len(relacoes) - visoes if distinguir else None,
            visoes=visoes if distinguir else None,
            campos=len(variaveis),
            por_base=dict(Counter(v.base for v in variaveis)),
            por_dimensao=dict(Counter(v.dimensao for v in variaveis)),
            por_prioridade=dict(Counter(v.prioridade for v in variaveis)),
        ),
    )
