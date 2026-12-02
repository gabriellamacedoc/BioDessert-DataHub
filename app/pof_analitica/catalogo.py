from app.pof_analitica.modelos import CatalogoDerivado, IndicadorDerivado, Precisao
from app.services.pof import FONTE

PRECISAO = Precisao(
    metodo_identificado=("O dicionário oficial descreve REP_POF_1 a REP_POF_200 como pesos bootstrap "
                         "para o cálculo de variância."),
    justificativa=("As 200 colunas foram conferidas no arquivo original. A memória de cálculo de alimentação "
                   "reproduz estimativas pontuais, mas a documentação verificada é insuficiente para reproduzir "
                   "a centralização, o fator de escala e a regra de domínios das réplicas nesta aplicação."),
    proximas_validacoes=[
        "Confirmar a fórmula oficial de variância e seus fatores para a revisão fixada.",
        "Recalcular numerador e denominador em cada réplica, validando domínios com denominador zero.",
        "Reproduzir um erro-padrão ou CV oficial antes de divulgar medidas de precisão.",
        "Documentar regras oficiais de classificação antes de emitir alertas de baixa precisão.",
    ],
)

FILTROS = ["recorte", "uf", "regiao", "situacao", "faixa", "categoria", "forma", "modulo",
           "codigo_produto", "contexto"]
FILTROS_DOMINIO = ["uf", "regiao", "situacao", "faixa"]
CHAVE = ("cod_upa", "num_dom", "num_uc")
FATOS_POR_RECORTE = ("aquisicoes", "classificacao_incerta")
FILTROS_REGISTRO = {
    **{tabela: ("v9001", "v9002", "modulo") for tabela in FATOS_POR_RECORTE},
    "produtos": ("v9001", "categoria", "contexto"),
}
DOMINIO = {
    "domicilios": ("cod_upa", "num_dom", "uf", "situacao", "peso_final"),
    "unidades_consumo": (*CHAVE, "renda_centavos"),
}
ECONOMIA = {
    **{tabela: (*CHAVE, "valor_deflacionado_centavos", "fator_anualizacao", "v9002")
       for tabela in FATOS_POR_RECORTE},
    **DOMINIO, "formas_aquisicao": ("codigo", "monetaria"),
}
OCORRENCIA = {**{tabela: CHAVE for tabela in FATOS_POR_RECORTE}, **DOMINIO}
COMPOSICAO = {**OCORRENCIA, "moradores": (*CHAVE, "cod_informante", "idade")}
QUALIDADE = {tabela: ("estado_valor_corrente", "valor_corrente_centavos", "imputado",
                     "valor_deflacionado_centavos", "deflator", "modulo", "cod_informante",
                     "seq_pai", "ultimo_mes", "numero_meses", "v9001")
             for tabela in FATOS_POR_RECORTE}
D = "Todas as UCs do domínio, inclusive as sem registro."
SEM = "Sem denominador."
LIMITE_VALOR = "Valor de aquisição não mede preço unitário, faturamento ou todo o mercado."
LIMITE_UC = "Ocorrência nos instrumentos. Não mede ingestão, frequência individual ou alcance anual."
LIMITE_COMPOSICAO = "Contagem amostral vinculada à UC. Nenhum perfil é atribuído ao consumidor do produto."
REGRA_ECONOMICA = "Soma do valor deflacionado em centavos / 100 × fator anual / 12 × PESO_FINAL."


def ficha(id, nome, definicao, formula, unidade, campos, denominador, finalidade, limites,
          natureza="estimativa_pontual", filtros=FILTROS):
    if filtros == FILTROS:
        campos = {
            tabela: tuple(dict.fromkeys((*campos.get(tabela, ()), *FILTROS_REGISTRO.get(tabela, ()))))
            for tabela in campos.keys() | FILTROS_REGISTRO.keys()
        }
    return IndicadorDerivado(
        id=id, nome_amigavel=nome, definicao=definicao, formula=formula, unidade=unidade,
        fonte=FONTE, campos_utilizados=[
            {"tabela": tabela, "campos": list(nomes), "catalogo": f"/dicionario?base=pof&tabela={tabela}"}
            for tabela, nomes in sorted(campos.items())
        ],
        denominador=denominador, filtros_aplicaveis=filtros, finalidade_frente_c=finalidade,
        limitacoes=limites, natureza=natureza,
    )


def catalogo():
    economia = [
        ficha("valor_mensal_expandido_rs", "Valor mensal total expandido", "Valor de todas as formas selecionadas.",
              REGRA_ECONOMICA, "R$/mês", ECONOMIA, SEM, "Comparar o valor de aquisição.", LIMITE_VALOR),
        *[
            ficha(campo, nome, definicao, REGRA_ECONOMICA + f" Restringe V9002 a {codigos}.",
                  "R$/mês", ECONOMIA, SEM, "Distinguir formas de acesso aos produtos.", LIMITE_VALOR)
            for campo, nome, definicao, codigos in (
                ("valor_monetario_mensal_expandido_rs", "Valor monetário expandido", "Aquisições monetárias.", "1–6"),
                ("valor_nao_monetario_mensal_expandido_rs", "Valor não monetário expandido",
                 "Aquisições como doação, troca e produção própria.", "7–11"),
                ("valor_outras_formas_mensal_expandido_rs", "Valor expandido de outras formas",
                 "Aquisições sem classificação monetária.", "12"),
            )
        ],
        ficha("valor_medio_mensal_aquisicao_por_uc_rs", "Valor médio mensal de aquisição por UC",
              "Valor mensal ponderado por UC.", "Valor mensal expandido / soma de pesos do domínio.",
              "R$/UC/mês", ECONOMIA, D, "Comparar domínios e categorias.", LIMITE_VALOR),
        ficha("desembolso_medio_mensal_por_uc_rs", "Desembolso médio mensal por UC",
              "Valor mensal médio para formas monetárias.", "Valor monetário expandido / soma de pesos do domínio.",
              "R$/UC/mês", ECONOMIA, D, "Contextualizar desembolso das UCs.", LIMITE_VALOR),
        ficha("participacao_categoria_no_valor", "Participação da categoria no valor",
              "Participação no recorte respeitando os demais filtros.",
              "Valor expandido da categoria / valor expandido do recorte sem filtro de categoria.",
              "fração", {**ECONOMIA, "produtos": ("v9001", "categoria")},
              "Valor expandido do recorte sob os mesmos filtros, exceto categoria.",
              "Comparar a composição econômica do recorte.", "Sem interpretação de participação no mercado."),
    ]
    ocorrencia = [
        ficha("registros_amostrais", "Registros na amostra", "Linhas selecionadas do recorte.",
              "COUNT das linhas selecionadas.", "registros", OCORRENCIA, SEM,
              "Avaliar a base observada.", "Uma UC pode contribuir com várias linhas.", "observado"),
        ficha("ucs_distintas_com_registro", "UCs amostrais distintas com registro",
              "UCs com pelo menos uma linha.", "COUNT das chaves compostas distintas.", "UCs",
              OCORRENCIA, SEM, "Comparar a ocorrência amostral.", LIMITE_UC, "observado"),
        ficha("ucs_amostrais_dominio", "UCs amostrais do domínio", "UCs elegíveis com ou sem registro.",
              "COUNT das UCs do domínio.", "UCs", DOMINIO, SEM,
              "Contextualizar a base da comparação.", LIMITE_UC, "observado", FILTROS_DOMINIO),
        ficha("ucs_ponderadas_dominio", "UCs ponderadas do domínio", "Base populacional expandida do domínio.",
              "Soma de PESO_FINAL sobre as UCs elegíveis.", "UCs ponderadas", DOMINIO, SEM,
              "Documentar o denominador ponderado.", LIMITE_UC, filtros=FILTROS_DOMINIO),
        ficha("ucs_ponderadas_com_registro", "UCs ponderadas com registro", "Expansão das UCs distintas com registro.",
              "Soma de PESO_FINAL uma vez por UC selecionada.", "UCs ponderadas", OCORRENCIA, SEM,
              "Comparar estimativas de ocorrência.", LIMITE_UC),
        ficha("proporcao_ponderada_ucs_com_registro", "Proporção ponderada de UCs com registro",
              "Parcela ponderada de UCs com linha selecionada.", "UCs ponderadas com registro / UCs ponderadas do domínio.",
              "fração", OCORRENCIA, D, "Comparar presença de registros entre domínios.", LIMITE_UC),
    ]
    qualidade = [
        ficha("qualidade_dos_registros", "Completude, aplicabilidade e estados do valor",
              "Contagens por campo e por recorte, incluindo o subgrupo do catálogo e a imputação.",
              "COUNT de valores correntes por estado, valores imputados e deflacionados. Por campo, "
              "COUNT de preenchidos, nulos, vazios e aplicáveis quando identificáveis.", "registros",
              {**QUALIDADE, "produtos": ("v9001", "subgrupo_ibge")}, SEM,
              "Identificar lacunas e qualificar as comparações.",
              "Estados do valor, imputação e aplicabilidade são medidas diferentes.", "observado"),
        ficha("renda_no_dominio", "Disponibilidade e zeros de renda",
              "UCs com renda ausente, zero ou negativa.", "COUNT de UCs por estado de RENDA_TOTAL.",
              "UCs", DOMINIO, SEM, "Interpretar a composição das faixas de renda.",
              "Renda total zero não identifica sua condição econômica por si só.", "observado", FILTROS_DOMINIO),
    ]
    perfil = [
        ficha("composicao_amostral", "Composição amostral das UCs",
              "UCs, vínculos de moradores e cobertura de idades nos dois grupos.",
              "COUNT da UC e dos moradores após agregação por UC, com idades completas quando todos têm idade conhecida.",
              "UCs e moradores", COMPOSICAO, SEM, "Contextualizar a composição domiciliar.", LIMITE_COMPOSICAO,
              "observado"),
        ficha("media_amostral_moradores_por_uc_vinculada", "Moradores por UC vinculada",
              "Média amostral dos moradores nas UCs com vínculo.",
              "Soma de moradores vinculados / UCs com moradores vinculados.", "moradores/UC", COMPOSICAO,
              "UCs com ao menos um morador vinculado no grupo.", "Contextualizar tamanho da UC.",
              LIMITE_COMPOSICAO, "observado"),
        ficha("proporcao_amostral_ucs_com_menores_entre_idades_completas", "UCs com menores",
              "Parcela amostral com menor de 18 anos entre as UCs de idades completas.",
              "UCs com menores e idades completas / UCs com idades completas.",
              "fração", COMPOSICAO, "UCs em que todos os moradores vinculados têm idade registrada.",
              "Avaliar a composição etária das UCs.", LIMITE_COMPOSICAO, "observado"),
    ]
    precisao = ficha(
        "precisao", "Situação da validação de precisão", "Verificação da documentação e das réplicas.",
        "Sem cálculo inferencial nesta etapa.", "estado", {}, SEM,
        "Distinguir evidência pontual de precisão validada.", PRECISAO.justificativa,
        "verificacao_metodologica", [],
    )
    return CatalogoDerivado(indicadores_derivados=[*economia, *ocorrencia, *qualidade, *perfil, precisao])
