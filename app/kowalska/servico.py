from collections import defaultdict

from fastapi import HTTPException

from app.kowalska import repositorio
from app.kowalska.modelos import (
    Dicionario, FiltrosDicionario, ListaResultados, Metodologia, Pagina, ResumoPesquisa,
)

LIMITACOES = [
    "Questionário eletrônico voluntário de maio a junho de 2021. A amostra não sustenta "
    "estimativas representativas do Brasil ou da Polônia.",
    "Os resultados são agregados publicados. Cruzamentos conjuntos de atributos demográficos não foram publicados.",
    "Intenção declarada e interesse em experimentar são conceitos distintos de compra observada.",
    "Painel treinado com uma única formulação. Dispersão das notas individuais não publicada.",
]
CONCEITOS_INOVACAO = {
    "experimentar": "O resumo (p. 793) descreve abertura a experimentar novos iogurtes.",
    "intencao_compra": "A discussão (p. 805) descreve disposição declarada de compra, acima de 80%.",
    "interesse": "A conclusão (p. 808) informa 80,4% de interesse em um produto inovador.",
    "aquisicao_efetiva": "Indisponível. Compra efetivamente realizada não foi medida.",
}
DEMOGRAFIA = {"sexo": "sexo", "faixa_etaria": "idade", "residencia": "residencia", "ocupacao": "ocupacao"}
PERFIL = frozenset(DEMOGRAFIA.values())
CRUZAMENTOS = {
    "frequencia": "sexo", "motivo": "residencia", "criterio": "idade", "motivacao": "ocupacao",
    "tipo": "idade", "textura": "idade", "forma": "sexo", "informacao": "residencia",
}
DESTAQUES = ("T1:r01:c3", "T3:r03:c7", "T6:r03:c7")


class Acervo:
    def __init__(self, tabelas):
        self.tabelas = tabelas
        self.origens = self.indexar("origem")
        self.categorias = self.indexar("categoria")
        self.variaveis = self.indexar("variavel")
        self.bases = self.indexar("base_agregacao")
        self.estratos = defaultdict(list)
        for item in tabelas["base_estrato"]:
            self.estratos[item["base_id"]].append(self.categorias[item["categoria_id"]])
        self.notas = self.indexar("observacao_auditoria")
        self.notas_resultados = defaultdict(list)
        self.notas_testes = defaultdict(list)
        for nota in self.notas.values():
            if nota["resultado_id"]:
                self.notas_resultados[nota["resultado_id"]].append(nota)
            if nota["teste_id"]:
                self.notas_testes[nota["teste_id"]].append(nota)

    def indexar(self, tabela):
        return {linha["id"]: linha for linha in self.tabelas[tabela]}

    def com_origem(self, linha):
        return {**linha, "origem": self.origens[linha["origem_id"]]}

    def base(self, base_id):
        return {**self.com_origem(self.bases[base_id]), "estratos": self.estratos[base_id]}

    def resultado(self, linha):
        base = self.base(linha["base_id"])
        variavel = self.variaveis.get(base["variavel_id"])
        categoria = self.categorias.get(linha["categoria_id"])
        notas = list(self.notas_resultados[linha["id"]])
        if linha["id"].startswith("F3:"):
            notas.append(self.notas["figura3_base"])
        if base["variavel_id"] == "motivo":
            notas.append(self.notas["motivo_filtro"])
        if linha["estado"] == "conflitante" and (
            base["variavel_id"] == "idade" or any(e["variavel_id"] == "idade" for e in base["estratos"])
        ):
            notas.extend(self.notas[id_] for id_ in ("idade_figura_tabelas", "idade_limites"))
        return {**self.com_origem(linha), "base": base, "variavel": variavel, "categoria": categoria,
                "ressalvas": [self.com_origem(nota) for nota in notas]}


def carregar():
    return Acervo(repositorio.ler())


def normalizar(valor):
    return valor.casefold().strip().replace("–", "-")


def corresponde(registro, filtro):
    if filtro is None:
        return True
    return bool(registro) and any(normalizar(registro[campo]) == normalizar(filtro)
                                  for campo in ("id", "nome_pt", "nome_original"))


def estado_compativel(linha, filtro):
    return linha["estado"] == filtro if filtro is not None else linha["estado"] != "conflitante"


def origem_compativel(origem, filtros):
    return ((filtros.tabela is None or origem["tabela"] == filtros.tabela) and
            (filtros.figura is None or origem["figura"] == filtros.figura))


def paginar(linhas, filtros):
    return {"total": len(linhas), "dados": linhas[filtros.offset:filtros.offset + filtros.limite],
            "limite": filtros.limite, "offset": filtros.offset}


def percentual(item):
    # As três famílias têm bases diferentes. Dentro de cada uma, ordena apenas na mesma base.
    for ordem, campo in enumerate(("pct_participantes", "pct_marcacoes", "pct_base_nao_explicitada")):
        if item[campo] is not None:
            return ordem, item["base"]["id"], -item[campo]
    return 3, item["base"]["id"], 0


def selecionar_demografia(variaveis, filtros):
    selecoes = [(dimensao, filtro) for nome, dimensao in DEMOGRAFIA.items()
                if (filtro := getattr(filtros, nome)) is not None]
    if len(selecoes) > 1:
        raise HTTPException(422, "O artigo não publica cruzamentos entre dimensões demográficas.")
    if not selecoes:
        return None
    dimensao, _ = selecoes[0]
    permitidas = PERFIL if variaveis == PERFIL else {CRUZAMENTOS.get(var) for var in variaveis}
    if dimensao not in permitidas:
        raise HTTPException(422, "Esse recorte demográfico não foi publicado nesta consulta.")
    return selecoes[0]


def listar_resultados(acervo, filtros, variaveis=None, componente=None):
    selecao = selecionar_demografia(variaveis or (), filtros)
    dados = []
    for linha in acervo.tabelas["resultado_agregado"]:
        base = acervo.bases[linha["base_id"]]
        var = base["variavel_id"]
        if variaveis is not None and var not in variaveis:
            continue
        if any(valor is not None and base["componente_id"] != valor for valor in (componente, filtros.componente)):
            continue
        if not estado_compativel(linha, filtros.estado_validacao):
            continue
        if not origem_compativel(acervo.origens[linha["origem_id"]], filtros):
            continue
        cat = acervo.categorias.get(linha["categoria_id"])
        opcoes = [cat] if cat else acervo.estratos[base["id"]]
        if not corresponde(acervo.variaveis.get(var), filtros.variavel):
            continue
        if filtros.categoria is not None and not any(corresponde(opcao, filtros.categoria) for opcao in opcoes):
            continue
        if selecao:
            dimensao, filtro = selecao
            estratos = [cat] if variaveis == PERFIL else acervo.estratos[base["id"]]
            if not any(estrato and estrato["variavel_id"] == dimensao and corresponde(estrato, filtro)
                       for estrato in estratos):
                continue
        dados.append(acervo.resultado(linha))
    if filtros.ordem == "frequencia_desc":
        dados.sort(key=lambda item: (item["contagem"] is None, -(item["contagem"] or 0)))
    elif filtros.ordem == "percentual_desc":
        dados.sort(key=percentual)
    return ListaResultados(**paginar(dados, filtros), limitacoes=LIMITACOES,
                           conceitos=CONCEITOS_INOVACAO if variaveis == {"interesse"} else {})


def listar_testes(acervo, filtros):
    dados = []
    for linha in acervo.tabelas["teste_associacao"]:
        var = acervo.variaveis[linha["variavel_id"]]
        estrato = acervo.variaveis[linha["estrato_variavel_id"]]
        if filtros.estratificacao and filtros.estratificacao != estrato["id"]:
            continue
        if (corresponde(var, filtros.variavel) and estado_compativel(linha, filtros.estado_validacao)
                and origem_compativel(acervo.origens[linha["origem_id"]], filtros)):
            dados.append({**acervo.com_origem(linha), "variavel": var, "estratificacao": estrato,
                          "ressalvas": [acervo.com_origem(nota) for nota in acervo.notas_testes[linha["id"]]]})
    if filtros.ordem == "coeficiente_desc":
        dados.sort(key=lambda item: -item["coeficiente"])
    return paginar(dados, filtros)


def listar_auditoria(acervo, filtros):
    resultados = acervo.indexar("resultado_agregado")
    dados = []
    for linha in acervo.notas.values():
        if filtros.estado_validacao and linha["estado"] != filtros.estado_validacao:
            continue
        if filtros.componente:
            resultado = resultados.get(linha["resultado_id"])
            componente = (acervo.bases[resultado["base_id"]]["componente_id"] if resultado else
                          "questionario" if linha["teste_id"] else None)
            if componente != filtros.componente:
                continue
        dados.append(acervo.com_origem(linha))
    if filtros.ordem == "pagina":
        dados.sort(key=lambda item: item["origem"]["pagina_impressa"])
    return paginar(dados, filtros)


def destaques(acervo):
    return [acervo.resultado(linha) for linha in acervo.tabelas["resultado_agregado"]
            if linha["id"] in DESTAQUES and linha["estado"] == "conferido"]


def contexto(acervo):
    return {"fonte": acervo.tabelas["fonte"][0], "componentes": acervo.tabelas["componente_estudo"],
            "limitacoes": LIMITACOES}


def resumo(acervo):
    inventario = [{"tabela": nome, "campos": len(linhas[0]), "registros": len(linhas)}
                  for nome, linhas in acervo.tabelas.items()]
    return ResumoPesquisa(**contexto(acervo), inventario=inventario,
                          resultados_agregados=len(acervo.tabelas["resultado_agregado"]) +
                          len(acervo.tabelas["teste_associacao"]),
                          registros_auxiliares=len(acervo.tabelas["auxiliar"]),
                          variaveis_analiticas=len(acervo.variaveis),
                          campos_documentados=sum(item["campos"] for item in inventario),
                          indicadores=destaques(acervo))


def metodologia(acervo):
    return Metodologia(
        **contexto(acervo),
        analise_estatistica="SPSS 26; qui-quadrado de independência, V de Cramér ou Phi; "
        "método exato ou Monte Carlo, com limiar p ≤ 0,05. Valores p impressos como 0.000 "
        "são conservados no literal e apresentados com limite aberto de 0,001.",
        registros_auxiliares=[{**acervo.com_origem(linha), "base": acervo.base(linha["base_id"])}
                             for linha in acervo.tabelas["auxiliar"]],
        referencias_externas=[acervo.com_origem(linha) for linha in acervo.tabelas["referencia_externa"]],
    )


def natureza(campo):
    nome, tabela = campo["campo"], campo["tabela"]
    if nome == "id" or nome.endswith("_id") or tabela in {"origem", "base_estrato"}:
        return "campo_tecnico"
    if nome in {"contagem", "media", "desvio_padrao", "peso", "valor", "valor_recalculado", "coeficiente",
                "chi2", "gl", "p", "p_mc", "p_limite", "p_mc_limite", "total_marcacoes"} or nome.startswith("pct_"):
        return "medida"
    return "metadado"


def dicionario(acervo, filtros: FiltrosDicionario):
    with repositorio.conectar() as db:
        campos = [{**campo, "natureza": natureza(campo)} for campo in repositorio.ler_dicionario(db)
                  if filtros.tabela is None or campo["tabela"] == filtros.tabela]
    if filtros.ordem == "campo":
        campos.sort(key=lambda campo: (campo["campo"], campo["tabela"]))
    return Dicionario(**paginar(campos, filtros), variaveis_analiticas=list(acervo.variaveis.values()),
                      categorias=list(acervo.categorias.values()))
