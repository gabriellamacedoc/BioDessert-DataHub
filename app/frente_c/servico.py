from fastapi import HTTPException

from app.amazon import repositorio as repositorio_amazon, servico as amazon
from app.fcq import repositorio as repositorio_fcq, servico as fcq
from app.freire import servico as freire
from app.freire.conteudo import LIMITACOES as LIMITACOES_FREIRE
from app.frente_c.modelos import Cartao, Denominador, Fonte, Secao, VisaoGeral
from app.kowalska import repositorio as repositorio_kowalska, servico as kowalska
from app.pof_analitica import servico as analitica
from app.pof_analitica.modelos import Selecao
from app.services import evidencias, pof

LIMITACOES_POF = [
    "Estimativas pontuais do recorte conservador, com precisão estatística ainda não determinada.",
    "Valores incluem aquisições não monetárias quando selecionadas. Não representam preço unitário ou faturamento.",
    "Ocorrência refere-se ao período observado nos instrumentos. Não mede ingestão ou preferência.",
]

PONTOS_FREIRE = (
    ("sabores", "Sabores", "/freire/sabores?ordem=frequencia_desc",
     (("morango", "freire:preferencias_sabores:1"), ("frutas_vermelhas", "freire:preferencias_sabores:2"))),
    ("ingredientes_funcionais", "Ingredientes funcionais", "/freire/ingredientes-funcionais",
     (("probioticos", "freire:ingredientes_funcionais_preferidos:1"),
      ("bioativos", "freire:ingredientes_funcionais_preferidos:2"))),
    ("motivacoes", "Motivações", "/freire/motivacoes", (("saude_intestinal", "freire:motivacoes_consumo:1"),)),
    ("barreiras", "Barreiras", "/freire/barreiras", (("preco", "freire:barreiras_consumo:1"), ("sabor_barreira", "freire:barreiras_consumo:2"))),
    ("percepcoes", "Percepções", "/freire/evidencias?dimensao=necessidades_e_percepcoes",
     (("consistencia_e_sabor", "freire:classes_tematicas:6"),
      ("facilidade_e_praticidade", "freire:classes_tematicas:8"))),
)


def cartoes_pof(total, categorias):
    denom = Denominador(valor=total.ucs_ponderadas_dominio, unidade="UCs ponderadas",
                        descricao="Todas as UCs do domínio nacional, incluindo as sem registro.")
    cards = []
    for id, titulo, valor, unidade, formula, limite, uso in (
        ("aquisicao_media", "Valor médio mensal de aquisição", total.valor_medio_mensal_aquisicao_por_uc_rs,
         "R$/UC/mês", "Valor mensal expandido das formas selecionadas ÷ peso do domínio.",
         LIMITACOES_POF[1], "Comparar a relevância econômica de categorias de referência."),
        ("desembolso_medio", "Desembolso monetário médio mensal", total.desembolso_medio_mensal_por_uc_rs,
         "R$/UC/mês", "Valor mensal expandido das formas monetárias 1–6 ÷ peso do domínio.",
         "A média inclui UCs sem registro e não informa preço unitário.",
         "Contextualizar o desembolso para produtos do recorte."),
        ("ocorrencia_ponderada", "UCs com registro de aquisição", total.proporcao_ponderada_ucs_com_registro,
         "fração de 0 a 1", "Peso das UCs distintas com registro ÷ peso de todas as UCs do domínio.",
         LIMITACOES_POF[2], "Contextualizar a ocorrência observada para planejar pesquisas de mercado."),
    ):
        cards.append(Cartao(
            id=id, titulo=titulo, descricao="Recorte conservador nacional da POF.", fonte="pof",
            resultado=valor, unidade=unidade, tipo_medida="estimativa_pontual_ponderada",
            denominador=denom if denom.valor else None,
            estado_resultado="disponivel" if total.registros_amostrais else "sem_registros",
            estado_validacao=None, precisao_estatistica="nao_determinada", margem_editorial=None,
            metodologia=formula, limitacao=limite, aplicacao_frente_c=uso,
            consulta_detalhada=("/pof/analitica/ocorrencia" if id == "ocorrencia_ponderada"
                                else "/pof/analitica/resumo-economico"),
        ))
    if categorias:
        categoria = categorias[0]
        if categoria.participacao_categoria_no_valor is not None:
            cards.append(Cartao(
                id="categoria_lider", titulo=categoria.rotulo, descricao="Maior valor mensal expandido no recorte.",
                fonte="pof", resultado=categoria.participacao_categoria_no_valor, unidade="fração de 0 a 1",
                tipo_medida="estimativa_pontual_ponderada",
                denominador=Denominador(valor=total.valor_mensal_expandido_rs, unidade="R$/mês",
                                        descricao="Valor mensal expandido do recorte conservador."),
                estado_resultado="disponivel", estado_validacao=None, precisao_estatistica="nao_determinada",
                margem_editorial=None, metodologia="Valor expandido da categoria ÷ valor expandido do recorte.",
                limitacao="Participação no recorte analítico. Não mede participação comercial no mercado.",
                aplicacao_frente_c="Escolher categorias de referência para investigação de sobremesas.",
                consulta_detalhada="/pof/analitica/categorias",
            ))
    return cards


def bloco_pof():
    disponivel = True
    cards = []
    try:
        with pof.conectar() as db:
            db.execute("BEGIN")
            selecao = Selecao()
            total, = analitica.indicadores(db, selecao, "total").dados
            categorias = analitica.indicadores(db, selecao, "categoria").dados
        cards = cartoes_pof(total, categorias)
        estado = "disponivel" if total.registros_amostrais else "sem_registros"
    except HTTPException as erro:
        if erro.status_code != 503:
            raise
        disponivel = False
        estado = "indisponivel"
    return (
        Fonte(id="pof", nome="POF 2024–2025 — IBGE", referencia=pof.FONTE,
              periodo_referencia="POF 2024–2025. Valores mensalizados. Revisão local de 30/11/2026.",
              dominio="Brasil, todas as UCs do domínio nacional.", filtros_aplicados={"recorte": "conservador"},
              estado="disponivel" if disponivel else "indisponivel", limitacoes=LIMITACOES_POF),
        Secao(tema="contexto_economico", titulo="Contexto econômico e de aquisição", fonte="pof",
              estado=estado, cartoes=cards),
    )


def cartao_freire(id, item, consulta):
    if item.percentual_publicado is not None:
        resultado = item.percentual_publicado
    elif item.valor_exato is not None:
        resultado = item.valor_exato
    else:
        resultado = item.valor_aproximado
    estado = ("indisponivel" if resultado is None else
              "aproximado" if item.valor_aproximado is not None and item.valor_exato is None else "disponivel")
    return Cartao(
        id=id, titulo=item.variavel, descricao=item.interpretacao_cientifica,
        fonte="freire", resultado=resultado, unidade=item.unidade_original or "unidade indisponível",
        tipo_medida=item.tipo_medida,
        denominador=(Denominador(valor=item.denominador, unidade=item.unidade_original or "unidade não declarada",
                                 descricao=item.origem_denominador)
                     if item.denominador is not None and item.origem_denominador else None),
        estado_resultado=estado, estado_validacao=item.estado_validacao,
        precisao_estatistica=None, margem_editorial=item.margem_editorial,
        metodologia=item.origem.referencia_artigo +
        (f" · {item.origem.metodo_extracao}" if item.origem.metodo_extracao else ""),
        limitacao=item.limitacoes[0], aplicacao_frente_c=item.aplicacao_frente_c, consulta_detalhada=consulta,
    )


def blocos_freire():
    disponivel = True
    periodo = None
    fichas = {}
    try:
        tabelas = evidencias.ler_evidencias()
        estudos = tabelas["estudos_cientificos"]
        periodo = estudos[0]["periodo"] if estudos else None
        fichas = {ficha.id: ficha for ficha in freire.qualificar(tabelas)}
    except evidencias.EvidenciasIndisponiveis:
        disponivel = False
    fonte = Fonte(
        id="freire", nome="Freire et al. — iogurte funcional", referencia=evidencias.FONTE,
        periodo_referencia=periodo, dominio="Participantes do estudo e corpus textual classificado.",
        filtros_aplicados={}, estado="disponivel" if disponivel else "indisponivel", limitacoes=LIMITACOES_FREIRE,
    )
    secoes = []
    for tema, titulo, consulta, referencias in PONTOS_FREIRE:
        cards = [cartao_freire(id, fichas[origem], consulta)
                 for id, origem in referencias if origem in fichas]
        estado = "indisponivel" if not disponivel else "disponivel" if cards else "sem_registros"
        secoes.append(Secao(tema=tema, titulo=titulo, fonte="freire", estado=estado, cartoes=cards))
    return fonte, secoes


DESTAQUES_KOWALSKA = {
    "T1:r01:c3": ("consumo_diario_kowalska", "Consumo diário de lácteos", "/kowalska/frequencia-consumo"),
    "T3:r03:c7": ("criterio_composicao_kowalska", "Composição como critério de escolha", "/kowalska/criterios-escolha"),
    "T6:r03:c7": ("iogurte_espesso_kowalska", "Preferência por iogurte espesso", "/kowalska/preferencias-textura"),
}


def bloco_kowalska():
    cartoes = []
    try:
        acervo = kowalska.carregar()
        for resultado in kowalska.destaques(acervo):
            id_, titulo, consulta = DESTAQUES_KOWALSKA[resultado["id"]]
            origem = resultado["origem"]
            cartoes.append(Cartao(
                id=id_, titulo=titulo, descricao="Resposta declarada na amostra de Kowalska et al.",
                fonte="kowalska", resultado=resultado["pct_participantes"], unidade="%",
                tipo_medida="percentual_de_participantes",
                denominador=Denominador(valor=resultado["base"]["n"], unidade="participantes",
                                        descricao="Base publicada para a coluna Total."),
                estado_resultado="disponivel", estado_validacao=resultado["estado"],
                precisao_estatistica=None, margem_editorial=None,
                metodologia=f'Tabela {origem["tabela"]}, p. {origem["pagina_impressa"]}; DOI {repositorio_kowalska.DOI}.',
                limitacao=kowalska.LIMITACOES[0], aplicacao_frente_c="Descrever o recorte de consumo e mercado do estudo.",
                consulta_detalhada=consulta,
            ))
        disponivel = True
    except HTTPException as erro:
        if erro.status_code != 503:
            raise
        disponivel = False
    return (
        Fonte(id="kowalska", nome="Kowalska et al. — consumo e inovação em lácteos",
              referencia=repositorio_kowalska.REFERENCIA, periodo_referencia="Maio a junho de 2021.",
              dominio="Questionário voluntário com 1.002 participantes.", filtros_aplicados={},
              estado="disponivel" if disponivel else "indisponivel", limitacoes=kowalska.LIMITACOES),
        Secao(tema="consumo_declarado", titulo="Consumo declarado e preferências em Kowalska", fonte="kowalska",
              estado=("indisponivel" if not disponivel else "disponivel" if cartoes else "sem_registros"),
              cartoes=cartoes),
    )


def fonte_fcq():
    try:
        with repositorio_fcq.conectar() as db:
            db.execute("SELECT n_registros FROM v_fcq_qualidade_base").fetchall()
        disponivel = True
    except HTTPException as erro:
        if erro.status_code != 503:
            raise
        disponivel = False
    return Fonte(id="fcq", nome="FCQ Brazil — motivações gerais de escolha alimentar",
                 referencia=repositorio_fcq.REFERENCIA, periodo_referencia="2019",
                 dominio="Questionário local na região de Limeira, SP. Motivações gerais de escolha alimentar.",
                 filtros_aplicados={}, estado="disponivel" if disponivel else "indisponivel",
                 limitacoes=fcq.LIMITACOES)


def fonte_amazon():
    try:
        with repositorio_amazon.conectar() as db:
            inicio, fim = db.execute("SELECT min(data_utc),max(data_utc) FROM avaliacao").fetchone()
        periodo = f"{inicio} a {fim}" if inicio and fim else None
        disponivel = True
    except HTTPException as erro:
        if erro.status_code != 503:
            raise
        periodo = None
        disponivel = False
    return Fonte(id="amazon", nome="Amazon Reviews 2023 — Grocery & Gourmet Food",
                 referencia=repositorio_amazon.REFERENCIA, periodo_referencia=periodo,
                 dominio="Recorte histórico de anúncios e avaliações do marketplace.", filtros_aplicados={},
                 estado="disponivel" if disponivel else "indisponivel", limitacoes=amazon.LIMITACOES)


def consultar_visao_geral() -> VisaoGeral:
    fonte_pof, secao_pof = bloco_pof()
    fonte_freire, secoes_freire = blocos_freire()
    fonte_kowalska, secao_kowalska = bloco_kowalska()
    fontes = [fonte_pof, fonte_freire, fonte_kowalska, fonte_fcq(), fonte_amazon()]
    if all(fonte.estado == "indisponivel" for fonte in fontes):
        raise HTTPException(503, "As fontes da visão geral estão indisponíveis.")
    return VisaoGeral(titulo="Visão geral da Frente C — Aquisição e Mercado",
                     fontes=fontes, secoes=[secao_pof, *secoes_freire, secao_kowalska])
