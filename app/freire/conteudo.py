from app.freire.modelos import AplicacaoProduto, Dimensao as D, TipoMedida as T

DIMENSOES = {
    "estudos_cientificos": (D.ESTUDO, T.METODOLOGICA),
    "perfil_demografico": (D.PERFIL, T.PARTICIPANTES),
    "preferencias_sabores": (D.SABORES, T.MENCOES),
    "ingredientes_funcionais_preferidos": (D.INGREDIENTES, T.SELECOES),
    "motivacoes_consumo": (D.MOTIVACOES, T.SELECOES),
    "barreiras_consumo": (D.BARREIRAS, T.SELECOES),
    "habitos_consumo": (D.HABITOS, T.PARTICIPANTES),
    "classes_tematicas": (D.CLASSES, T.CORPUS),
    "evidencias_qualitativas": (D.QUALITATIVAS, T.QUALITATIVA),
    "limitacoes_estudos": (D.LIMITACOES, T.METODOLOGICA),
}

INTERPRETACOES = {
    D.PERFIL: "Descreve a composição do grupo analisado dentro da categoria demográfica indicada.",
    D.SABORES: "Frequência de menções aos sabores publicados para iogurte funcional.",
    D.INGREDIENTES: "Opção de ingrediente selecionada após a apresentação dos aditivos no questionário.",
    D.MOTIVACOES: "Motivo considerado mais importante na pergunta sobre consumir ou considerar o consumo.",
    D.BARREIRAS: "Obstáculo relatado para consumir iogurte funcional, segundo as opções do questionário.",
    D.HABITOS: "Frequência autodeclarada de consumo de iogurte na versão indicada.",
    D.CLASSES: "Participação da classe na distribuição do corpus textual classificado.",
    D.QUALITATIVAS: "Síntese editorial de achados existentes, com vínculos às fichas que a sustentam.",
    D.LIMITACOES: "Nota de método ou disponibilidade que delimita o uso dos resultados.",
}

LIMITACOES = [
    "Questionário online com amostragem por bola de neve, concentração no Sudeste e predomínio feminino.",
    "Resultados declarados sobre iogurte funcional. A transferência para sobremesas exige validação.",
    "O acervo contém resultados agregados. Cruzamentos entre respostas individuais não estão disponíveis.",
    "A margem de leitura das figuras é editorial e não representa um intervalo de confiança.",
]


def identificador(tabela: str, numero: int) -> str:
    return f"freire:{tabela}:{numero}"


CLASSES = "classes_tematicas"
SABORES = "preferencias_sabores"
INGREDIENTES = "ingredientes_funcionais_preferidos"
MOTIVACOES = "motivacoes_consumo"
BARREIRAS = "barreiras_consumo"
QUALITATIVAS = "evidencias_qualitativas"

# As dimensões transversais apontam para fichas canônicas.
SENSORIAIS = {
    *(identificador(SABORES, i) for i in range(1, 11)),
    identificador(CLASSES, 6), identificador(BARREIRAS, 2),
}
PERCEPCOES = {
    *(identificador(CLASSES, i) for i in range(1, 9)),
    identificador(MOTIVACOES, 1), identificador(BARREIRAS, 5),
}
REFERENCIAS_SINTESES = {
    1: [identificador(MOTIVACOES, 1)],
    2: [identificador(INGREDIENTES, 1), identificador(INGREDIENTES, 2)],
    3: [identificador(BARREIRAS, 1), identificador(BARREIRAS, 2)],
    4: [identificador(CLASSES, i) for i in range(1, 9)],
}
DESTAQUES = {
    identificador(SABORES, 1): "Maior contagem de menções entre os dez sabores da tabela publicada.",
    identificador(INGREDIENTES, 1): "Ingrediente mais citado no texto da seção 3.3.",
    identificador(MOTIVACOES, 1): "Principal motivação no texto, com quase 90 menções.",
    identificador(BARREIRAS, 1): "O texto identifica preço como principal barreira. A contagem é uma leitura da figura.",
    identificador(BARREIRAS, 2): "Segunda maior barra na Figura 4C, com contagem aproximada.",
}


def aplicacao(id, caracteristica, evidencias, observado, interpretacao, uso, hipotese, limite, informacao):
    return AplicacaoProduto(
        id=id, caracteristica=caracteristica,
        evidencias=[identificador(tabela, numero) for tabela, numero in evidencias],
        resultado_observado=observado, interpretacao=interpretacao, possivel_aplicacao=uso,
        hipotese_a_testar=hipotese, limitacao=limite, informacao_adicional=informacao,
    )


APLICACOES = (
    aplicacao("sabor", "Sabor", [(SABORES, 1), (SABORES, 2), (SABORES, 3)],
              "Morango teve 50 menções, frutas vermelhas 42 e baunilha 13.",
              "Os resultados ajudam a selecionar sabores para comparação.",
              "Comparar protótipos de morango e frutas vermelhas com uma referência de baunilha.",
              "Os sabores mais mencionados para iogurte terão maior agrado na sobremesa.",
              "Menções declaradas sem denominador e sem degustação de sobremesa.",
              "Teste cego de aceitação com formulações comparáveis e público-alvo definido."),
    aplicacao("textura", "Textura e consistência", [(CLASSES, 6), (BARREIRAS, 2)],
              "Consistência e sabor compõem uma classe lexical. Sabor aparece entre as barreiras.",
              "A experiência sensorial merece avaliação conjunta com o sabor.",
              "Comparar protótipos com consistências diferentes e o mesmo sabor.",
              "Uma consistência cremosa elevará o agrado sem prejudicar a percepção de leveza.",
              "A classe textual não mede intensidade, viscosidade nem aceitação.",
              "Medições de textura e respostas sensoriais a protótipos controlados."),
    aplicacao("ingredientes", "Ingredientes funcionais", [(INGREDIENTES, 1), (INGREDIENTES, 2)],
              "Probióticos e bioativos tiveram 75 e 49 menções registradas.",
              "Essas categorias podem orientar quais conceitos apresentar primeiro.",
              "Comparar conceitos com ingrediente explicitado e uma referência sem destaque no rótulo.",
              "Identificar o ingrediente aumenta a compreensão do conceito.",
              "Menções após opções explicadas, sem demonstração de efeito clínico ou desempenho da formulação.",
              "Teste de compreensão do conceito e medidas independentes de desempenho do produto."),
    aplicacao("beneficios", "Benefícios percebidos", [(MOTIVACOES, 1), (CLASSES, 1)],
              "Saúde intestinal aparece com quase 90 menções e integra uma classe textual.",
              "O tema faz parte do vocabulário espontâneo ou declarado do grupo.",
              "Investigar como participantes interpretam descrições do conceito.",
              "Uma descrição clara reduz interpretações indevidas sobre possíveis benefícios.",
              "Associação e motivação relatadas não estabelecem benefício clínico.",
              "Entrevistas de compreensão sobre os textos propostos e validação independente de alegações."),
    aplicacao("praticidade", "Praticidade", [(MOTIVACOES, 6), (CLASSES, 2), (CLASSES, 8)],
              "Praticidade aparece como opção de motivação e em duas classes textuais.",
              "O preparo e a facilidade de consumo são atributos candidatos.",
              "Comparar versão pronta para consumo com alternativa que exige preparo.",
              "A versão pronta se encaixará melhor em determinadas ocasiões de consumo.",
              "As respostas não medem uso real de uma embalagem ou formato.",
              "Teste de uso e observação de ocasiões com protótipos concorrentes."),
    aplicacao("preco", "Preço", [(BARREIRAS, 1), (QUALITATIVAS, 3)],
              "O texto destaca preço como principal barreira. A barra corresponde a cerca de 71 menções.",
              "O preço merece uma medida própria no teste de conceito.",
              "Apresentar preços comparáveis para uma mesma descrição e porção.",
              "A escolha mudará entre faixas de preço mesmo com o conceito constante.",
              "A barreira relatada não estima disposição a pagar nem elasticidade.",
              "Avaliação de escolha com preços explicitados e amostragem adequada."),
    aplicacao("acucar", "Açúcar e restrições alimentares", [(CLASSES, 7), (BARREIRAS, 4)],
              "Açúcar e dietas específicas aparecem no corpus. A figura agrupa intolerância e alergia em uma opção.",
              "Preferência por menor dulçor e restrições alimentares precisam de perguntas distintas.",
              "Explorar dulçor e clareza da informação de composição em testes próprios.",
              "Uma versão menos doce pode ser bem aceita por parte do público.",
              "A fonte não separa alergia de intolerância nem mede teor preferido ou segurança do produto.",
              "Teste de intensidade de dulçor e identificação separada das restrições declaradas."),
    aplicacao("formato_porcao", "Formato e porção", [(CLASSES, 8), (MOTIVACOES, 6)],
              "O corpus inclui facilidade e praticidade. Não há medida direta de formato ou porção.",
              "A praticidade oferece um ponto de partida indireto para investigar formatos.",
              "Comparar apresentações de porção individual e compartilhável.",
              "Uma porção individual será preferida em ocasiões fora de casa.",
              "As classes não estabelecem volume, ocasião nem preferência por embalagem.",
              "Teste de escolha de embalagem e tamanho com ocasiões de consumo definidas."),
)
