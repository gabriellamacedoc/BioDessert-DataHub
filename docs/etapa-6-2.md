# Etapa 6.2 — Descobertas e consulta dos dados

Prévia local isolada em `http://127.0.0.1:8003/dashboard/`. A etapa 6.1 continua na porta 8002. O código do serviço e a seleção dos bancos são os mesmos. Para iniciar a prévia, use o comando do [guia da etapa 6](interface-pesquisa.md), trocando a porta para 8003, a partir da cópia isolada. Para encerrar, use Ctrl+C no terminal da prévia.

## Navegação

- **Início.** Resultados com fonte antes dos totais de cobertura.
- **Descobertas da pesquisa.** Oito perguntas, fichas por publicação, mapas de cobertura, comparações lado a lado com a unidade de cada estudo e oportunidades.
- **Produtos e mercado.** Frequências no catálogo, catálogo e fichas, nutrição, ofertas e avaliações.
- **Banco de dados.** Inventário, consulta integral filtrável, páginas de registro e perfil por variável. Inclui as dez tabelas de Freire. A análise nutricional é uma visão do catálogo, sem duplicar linhas.
- **Fontes e metodologia.** Fichas de fonte, dicionário, qualidade e versões.

## Critérios e denominadores

| Indicador | Cálculo e unidade | Limite |
|---|---|---|
| Mais encontrado | Contagem de produtos por valor no catálogo ou escopo principal. Em campos multivalorados cada termo conta no máximo uma vez por produto. Percentual = produtos com o termo / produtos com informação naquele campo. | Frequência de rótulo e cadastro. Somar categorias pode exceder o número de produtos. As tags de origem são preservadas, com tradução de rótulo para algumas tags comuns. |
| Mais estudado | Contagem de IDs distintos dentro de cada categoria registrada no consolidado. Quantidade de resultados aparece separada. | Categorias de extração, sem inferir cobertura de toda a literatura. A mesma publicação pode contar em vários temas. O catálogo de ingredientes e os estudos não compartilham uma taxonomia de ingredientes suficientemente normalizada para um ranking de ingredientes por publicação. |
| Mais mencionado em Freire | Usam-se as contagens de menções conferidas e, em outro ranking, as aproximações. Ordenação decrescente com nome para desempate. | Não há percentual sem denominador. Não são respostas individuais, votação, preferência medida ou análise de sentimento. |
| Preferência e barreiras por estudo | Nas texturas do estudo 10, etapa lista, grupo positivo, usam-se os percentuais publicados com n = 66. Nas barreiras do estudo 31, usam-se contagens de pessoas com n = 222 e percentual = contagem / 222. | Cada ranking usa somente um recorte de um estudo. As menções de Freire e as contagens de pessoas do estudo 31 ficam lado a lado com unidades distintas. |
| Tema e publicação | Grupos usam as categorias registradas no consolidado e as seções documentadas de Freire. Na ficha, até três exemplos priorizam temas da Frente C e medidas com denominador; empates usam ordem do registro. | A seleção não usa a magnitude do valor. Uma categoria sem codificação compatível não prova ausência do tema no artigo. |
| Consumo alimentar | Contagem de linhas no primeiro recordatório, por código. Percentual = linhas do código / 609 linhas do recorte. Média em g/linha é aritmética. | EUA, ciclo 2017–2018. Pessoas podem aparecer em vários códigos e não são somadas. POF permanece candidata local, apenas com metadados. |
| Avaliações | Contagens de menções e total de avaliações da categoria. | Uma avaliação pode mencionar vários temas. Não é satisfação, polaridade ou preferência. |
| Preços e nutrição | Ofertas em BRL e BRL/100 g quando há massa comparável. Médias e quartis nutricionais usam valores analíticos válidos. | Mercado de uma rede e data. Em nutrição, zero é um valor quando informado. Campos nulos e seis pendências permanecem como no banco. |
| Perfil de variável | Distintos e frequências preservam o valor exato. Preenchidos excluem nulos e textos vazios. Válidos também exigem número finito quando numérico e excluem pendências nutricionais identificadas para o campo. Cobertura = válidos / registros do conjunto. | Validade estrutural para exploração, sem validação científica adicional. Valores distintos não são conceitos distintos em campos multivalorados. |

A ciência busca todas as páginas da API de 100 linhas, e o catálogo usa o limite existente de 1.000, acima dos 298 registros. Rankings e listas exibem todos os valores por paginação. Não foi realizada nova coleta ou classificação das fontes científicas.

## Inventário e exemplos conferidos

- Catálogo v2.1, 298 produtos, 91 campos incluindo o ID. Cálcio tem 159 preenchidos em 298. No catálogo completo, Natural aparece em 49 dos 171 produtos com sabor identificado e Morango aparece em 48. Entre as tags de ingredientes, `en:dairy` aparece em 144 dos 183 registros com tags.
- Distribuição 2026.11.27, 1.320 resultados de ciência, 37 agregados de consumo, 11 registros do catálogo complementar, oito ofertas e quatro agregados de avaliações. O total 1.380 reúne unidades diferentes.
- Freire, dez tabelas históricas e 84 linhas contando o cadastro do estudo. Exemplos: 50 menções a morango e cerca de 71 ao preço como barreira.
- Estudo 10, cremoso apresenta o maior percentual registrado no recorte positivo da lista livre, 68%, n = 66. Estudo 31, preço elevado aparece em 95 pessoas, n = 222. Não foi inferida uma preferência geral por sabor.
- A biblioteca tem 15 IDs com título e autoria coerentes e DOI por ID quando disponível. O dicionário tem 339 chaves distintas de base/tabela/campo e 160 nomes técnicos distintos. A repetição do nome em tabelas diferentes não equivale a uma nova variável analítica independente.

## Lacunas

A plataforma não agrupa porcentagens incompatíveis, não calcula convergências automáticas e não inventa denominadores. Renda comparável, comportamento de recompra, escolha de sabores em uma pergunta padronizada e uma medida nacional de aceitação não podem ser inferidos dos agregados disponíveis. Permanecem locais as hipóteses, microdados, extratos individuais de avaliações, resultados candidatos POF e os seis arquivos com redistribuição pendente. A identificação FACEPE / Frente C foi preservada.

## Testes e comparação

Os scripts e capturas da prévia estão em `.etapa62/`. A suíte original usa os mesmos comandos de regressão da etapa 6.1. O cenário de compreensão é uma inspeção automatizada e heurística com perguntas de pesquisa, sem teste com usuários reais.
