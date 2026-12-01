from app.catalogo.modelos import CategoriaAusencia as A
from app.catalogo.modelos import Dimensao as D, Prioridade as P, campo


def metodo(nome, rotulo, origem, unidade, descricao, limite, ausencia=None, categorias_ausencia=()):
    return campo(nome, rotulo, origem, unidade, D.METODO, P.METODOLOGICO, descricao,
                 "Documentar a fonte, o instrumento ou a qualidade da evidência.",
                 "Permitir conferir a interpretação e a rastreabilidade das evidências de Freire.",
                 limite, ausencia, categorias_ausencia)


def chave(nome, rotulo, descricao):
    return campo(nome, rotulo, "Identificador criado na extração local", "identificador",
                 D.TECNICOS, P.TECNICO, descricao, "Vincular e rastrear linhas do acervo.",
                 "Sustentar a auditoria do vínculo com o estudo.", "Identifica uma linha agregada, não uma pessoa.")


bibliografia = (
    metodo("doi", "DOI do artigo", "Identificador bibliográfico", "identificador", "DOI da publicação.",
           "O mesmo estudo é referenciado em todas as tabelas."),
    metodo("fonte", "Endereço da publicação", "URL do DOI", "URL", "Endereço da publicação para consulta.",
           "O endereço aponta para o artigo de origem."),
)
status = metodo("status_validacao", "Estado de validação", "Classificação editorial da extração", "estado",
                "Indica conferência no PDF, aproximação, conflito ou indisponibilidade.",
                "Conferido indica presença na fonte, sem atestar representatividade ou precisão estatística.")
observacoes = metodo("observacoes", "Notas de interpretação", "Anotações da extração", "texto",
                     "Notas sobre divergência, cálculo, escopo ou ausência.",
                     "Use junto da unidade, do denominador e da referência de origem.",
                     "Nenhuma observação foi registrada nesta linha, quando ausente.", (A.SEM_ANOTACAO,))

estudo = (
    chave("id", "Identificador do estudo", "Chave interna da ficha do estudo."),
    *bibliografia,
    metodo("titulo", "Título do artigo", "Título da publicação", "texto", "Título bibliográfico completo.",
           "O objeto do artigo é iogurte funcional."),
    metodo("autores", "Autoria", "Autores da publicação", "texto", "Autoria em forma abreviada.",
           "A lista nominal completa está na publicação."),
    metodo("ano", "Ano da publicação", "Ano do volume", "ano", "Ano bibliográfico do volume.",
           "A coleta ocorreu em período distinto."),
    metodo("revista", "Periódico", "Periódico da publicação", "texto", "Nome do periódico.",
           "O periódico identifica a publicação de referência."),
    metodo("referencia", "Referência bibliográfica", "Citação compilada na extração", "texto",
           "Citação do volume, parte e número do artigo.", "A referência descreve um único estudo."),
    metodo("amostra", "Amostra analítica", "Seção 2.1", "participantes",
           "Número de respostas retidas para análise.", "Não equivale ao denominador de toda pergunta."),
    metodo("respostas_iniciais", "Respostas recebidas", "Seção 2.1", "respostas",
           "Total recebido antes das exclusões.", "Inclui respostas que não entraram na análise."),
    metodo("excluidas", "Respostas excluídas", "Derivado dos totais da seção 2.1", "respostas",
           "Diferença entre respostas iniciais e retidas.", "A diferença não discrimina motivo de cada exclusão."),
    metodo("perguntas", "Número de perguntas", "Seção 2.3", "perguntas",
           "Número de perguntas do questionário.", "As perguntas completas não são reproduzidas no catálogo."),
    metodo("periodo", "Período de coleta", "Seção 2.2", "período", "Intervalo de coleta do questionário.",
           "Trata-se de uma coleta transversal."),
    metodo("metodologia", "Método do estudo", "Seções 2.1 a 2.4", "texto",
           "Resumo do recrutamento, questionário e análise.", "A bola de neve limita extrapolação nacional."),
    metodo("palavras_distintas", "Palavras distintas no corpus", "Seção 3.2", "palavras",
           "Número de palavras diferentes reportadas.", "Não representa participantes nem respostas."),
    metodo("ocorrencias", "Ocorrências no corpus", "Seção 3.2", "ocorrências textuais",
           "Número total de ocorrências textuais reportadas.", "Não é denominador para preferências ou hábitos."),
    status, observacoes,
    metodo("microdados", "Disponibilidade de microdados", "Seção Data availability", "texto",
           "Registra as condições descritas pelo artigo e a ausência de microdados no acervo.",
           "O catálogo usa somente resultados agregados."),
    metodo("reutilizacao", "Condições de reutilização", "Avaliação da extração e seção Data availability",
           "texto", "Informa o estado da verificação de condições de reutilização.",
           "A licença dos microdados não foi confirmada."),
    metodo("apendices", "Disponibilidade dos apêndices", "Seções 2 e 3 e Supplementary data", "texto",
           "Registra referências aos apêndices e disponibilidade local.",
           "Os apêndices não compõem o acervo auditado."),
)

# Dimensão, referência, unidade de frequência e uso específico de cada conjunto agregado.
TEMAS = {
    "perfil_demografico": (D.DEMOGRAFIA, "Seção 3.5 e Figura 6A–E", "participantes",
        "Caracterizar o grupo estudado e seus desequilíbrios.",
        "Os totais por dimensão somam 176. Denominadores não declarados e escolaridade conflitante."),
    "preferencias_sabores": (D.SENSORIAL, "Tabela 2", "menções",
        "Selecionar sabores candidatos a um teste sensorial de sobremesa.",
        "São os dez sabores publicados. Menção não mede aceitação sensorial nem intenção de compra."),
    "ingredientes_funcionais_preferidos": (D.INGREDIENTES, "Seção 3.3 e Figura 4A", "menções",
        "Priorizar ingredientes ou conceitos para investigação.",
        "Respostas a opções apresentadas. Menções não demonstram eficácia do ingrediente."),
    "motivacoes_consumo": (D.MOTIVACOES, "Seção 2.3.2 e Figura 4B", "menções",
        "Identificar motivações para explorar em testes de conceito.",
        "São motivações declaradas. Parte das contagens é aproximada e algumas opções não têm valor publicado."),
    "barreiras_consumo": (D.BARREIRAS, "Seção 2.3.2 e Figura 4C", "menções",
        "Identificar obstáculos relatados para orientar atributos de produto.",
        "As barras são aproximadas. Preço percebido não mede disposição a pagar."),
    "classes_tematicas": (D.PERCEPCOES, "Seção 3.2 e Tabela 1", "segmentos textuais",
        "Explorar associações de sabor, consistência, saúde e praticidade.",
        "Classes do corpus textual. Seus percentuais não indicam proporção de consumidores."),
    "habitos_consumo": (D.HABITOS, "Seções 2.1 e 3.5 e Figura 6F", "participantes",
        "Descrever frequência declarada de iogurte para formular hipóteses.",
        "As duas versões publicadas divergem. Frequência declarada não mede ingestão observada."),
    "limitacoes_estudos": (D.METODO, "Seções 2.1, 3.5, 3.6 e Data availability", "sem contagem aplicável",
        "Aplicar as limitações do estudo à interpretação das evidências.",
        "Notas de método sem medida quantitativa de mercado."),
    "evidencias_qualitativas": (D.QUALITATIVAS, "Seções 3.2, 3.3 e conclusão", "sem contagem aplicável",
        "Sintetizar evidências para formular hipóteses de sobremesas.",
        "Síntese de resultados já publicados. Não constitui observação independente."),
}

AUSENCIAS = {
    "descricao": "A extração registra o rótulo e as medidas, sem descrição narrativa adicional.",
    "frequencia_absoluta": "Contagem exata não informada, ou resultado de natureza qualitativa.",
    "percentual": "Percentual não publicado ou sem aplicação à medida.",
    "unidade": "Nenhuma medida quantitativa publicada ou aplicável à linha.",
    "denominador": "Denominador não declarado na fonte ou não aplicável a uma linha qualitativa.",
    "frequencia_aproximada": "Sem estimativa visual ou textual aplicável à linha.",
    "incerteza_aproximada": "Sem leitura visual com margem atribuída. Um valor aproximado no texto pode vir sem margem.",
}


# Somente medidas aplicáveis com algum valor no acervo recebem prioridade temática.
MEDIDAS_DISPONIVEIS = {
    "perfil_demografico": {"frequencia_absoluta", "percentual", "frequencia_aproximada"},
    "preferencias_sabores": {"frequencia_absoluta"},
    "ingredientes_funcionais_preferidos": {"frequencia_absoluta", "frequencia_aproximada"},
    "motivacoes_consumo": {"frequencia_aproximada"},
    "barreiras_consumo": {"frequencia_aproximada"},
    "classes_tematicas": {"descricao", "percentual"},
    "habitos_consumo": {"frequencia_absoluta", "percentual"},
    "limitacoes_estudos": {"descricao"},
    "evidencias_qualitativas": {"descricao"},
}
CAMPOS_DE_MEDIDA = {"descricao", "frequencia_absoluta", "percentual", "frequencia_aproximada"}


def categorias_ausencia(tabela, nome):
    if nome not in AUSENCIAS:
        return ()
    if nome == "descricao" or tabela in ("limitacoes_estudos", "evidencias_qualitativas"):
        return (A.ESTRUTURAL,)
    return (A.INDISPONIVEL, A.ESTRUTURAL) if nome in (
        "percentual", "frequencia_aproximada", "incerteza_aproximada"
    ) else (A.INDISPONIVEL,)



def resultados(tabela):
    dimensao, origem, unidade, aplicacao, limite = TEMAS[tabela]
    prioridade = P.METODOLOGICO if dimensao == D.METODO else (
        P.COMPLEMENTAR if dimensao in (D.DEMOGRAFIA, D.HABITOS, D.PERCEPCOES, D.QUALITATIVAS) else P.ANALITICO
    )

    def tema(nome, rotulo, tipo_unidade, descricao, finalidade, complemento=""):
        if nome in CAMPOS_DE_MEDIDA and nome not in MEDIDAS_DISPONIVEIS[tabela]:
            return metodo(nome, rotulo, origem, tipo_unidade, descricao,
                          (limite + " " + complemento).strip(), AUSENCIAS[nome],
                          categorias_ausencia(tabela, nome))
        return campo(nome, rotulo, origem, tipo_unidade, dimensao, prioridade, descricao,
                     finalidade, aplicacao, (limite + " " + complemento).strip(), AUSENCIAS.get(nome),
                     categorias_ausencia(tabela, nome))

    campos = (
        chave("id", "Identificador da linha", "Identificador da extração dentro de cada tabela."),
        chave("id_estudo", "Identificador do estudo vinculado", "Chave que referencia a ficha bibliográfica."),
        tema("categoria", "Categoria do resultado", "rótulo", "Tema ou dimensão que agrupa o resultado.",
             "Organizar resultados de mesma natureza."),
        tema("variavel", "Opção ou resultado extraído", "rótulo", "Nome da opção, classe, grupo ou resultado.",
             "Identificar o significado da linha sem confundir repetições com registros individuais."),
        tema("descricao", "Descrição do resultado", "texto", "Síntese narrativa quando disponível.",
             "Interpretar o conteúdo qualitativo do resultado."),
        tema("frequencia_absoluta", "Frequência transcrita", unidade, "Contagem extraída diretamente.",
             "Comparar contagens da mesma unidade e origem."),
        tema("percentual", "Percentual publicado", "%", "Percentual registrado na fonte.",
             "Descrever composição ou participação textual conforme a unidade.",
             "Preserva o percentual publicado, mesmo quando não reconcilia com os totais."),
        metodo("unidade", "Unidade do resultado", "Definida na extração a partir da fonte", "rótulo",
               "Indica o que está sendo contado ou medido.", "Não combinar unidades diferentes na mesma medida.",
               AUSENCIAS["unidade"], categorias_ausencia(tabela, "unidade")),
        metodo("denominador", "Denominador declarado", origem, unidade,
               "Base da medida registrada quando identificada na fonte.",
               "A amostra total não substitui o denominador ausente.",
               AUSENCIAS["denominador"], categorias_ausencia(tabela, "denominador")),
        metodo("pagina", "Página de origem", "Localização registrada na extração", "página",
               "Página de referência do resultado.", "Consulte também tabela_figura para a referência completa."),
        metodo("tabela_figura", "Referência no artigo", "Localização registrada na extração", "referência",
               "Tabela, figura, seção ou trecho de origem.", "Texto e figura podem documentar versões divergentes."),
        metodo("metodo_extracao", "Método de extração", "Registro editorial local", "texto",
               "Descreve como o dado foi transcrito, sintetizado ou estimado.",
               "A leitura gráfica e a transcrição direta têm precisões diferentes."),
        status, observacoes, *bibliografia,
        tema("frequencia_aproximada", "Frequência aproximada", unidade,
             "Estimativa visual ou valor aproximado publicado no texto.",
             "Comunicar a ordem de grandeza quando a contagem exata está indisponível.",
             "A estimativa deve aparecer explicitamente como aproximada."),
        metodo("incerteza_aproximada", "Margem de leitura da figura", "Estimativa editorial da extração",
               unidade, "Margem atribuída à leitura visual quando aplicável.",
               "Não representa erro amostral nem intervalo de confiança.",
               AUSENCIAS["incerteza_aproximada"], categorias_ausencia(tabela, "incerteza_aproximada")),
    )
    if tabela == "classes_tematicas":
        campos += (
            tema("termos_associados", "Termos associados à classe", "texto", "Vocabulário ligado à classe lexical.",
                 "Identificar associações feitas nas respostas."),
            tema("necessidades", "Necessidades associadas", "texto", "Síntese de necessidades da classe.",
                 "Interpretar atributos valorizados no corpus."),
            tema("preferencias", "Preferências interpretadas", "texto", "Síntese de preferências da classe.",
                 "Identificar atributos a investigar em testes."),
            tema("motivacoes", "Motivações interpretadas", "texto", "Síntese das motivações ligadas à classe.",
                 "Identificar razões possíveis para explorar em pesquisa."),
            tema("implicacoes_produto", "Implicações para produto", "texto",
                 "Interpretação de possíveis traduções da classe para o produto.",
                 "Formular hipóteses de conceito, sem convertê-las em resultados de aceitação."),
        )
    return campos


TABELAS = {"estudos_cientificos": estudo, **{tabela: resultados(tabela) for tabela in TEMAS}}
