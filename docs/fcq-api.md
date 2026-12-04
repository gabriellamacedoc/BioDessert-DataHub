# FCQ Brazil na API local

Fonte independente de POF/IBGE, Freire e Kowalska. O DataHub usa o SQLite já validado em `data/fcq/fcq.sqlite3` e seu dicionário em `data/fcq/dicionario_de_dados.csv`. A API abre o banco com `mode=ro` e `query_only`. As 14 operações estão no Swagger e no ReDoc do modo local. O modo público conserva as cinco operações preexistentes.

Da Cunha, D. (2021). *Food Choice motives in a Brazilian sample - Food Choice Questionnaire*. Mendeley Data, v2, licença CC BY 4.0. A versão citada pelo artigo é a v1, cujos quatro arquivos são idênticos aos da v2 por SHA-256. Marsola, Cunha, Carvalho-Ferreira e da Cunha publicaram a análise em *Foods* em 2020, artigo 1114, e o artigo de dados em *Data in Brief*, volume 40, artigo 107703, on-line em 2021 e na edição de 2022. [Depósito v2](https://doi.org/10.17632/4g5t95nnxf.2) · [Licença CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Artigo original](https://doi.org/10.3390/foods9081114) · [Artigo de dados](https://doi.org/10.1016/j.dib.2021.107703)

## Consultas GET

| Rota | Resultado |
|---|---|
| `/fcq/resumo` | Fonte, dimensões, 51 campos lógicos e inventário |
| `/fcq/metodologia` | Procedência, hashes, instrumento, licença, denominadores e incompatibilidade entre planilhas |
| `/fcq/perfil-socioeconomico` | Perfil bruto por código ou faixa etária, com proteção de grupos pequenos |
| `/fcq/questionario` | Escala 1–7 e cobertura da correspondência item–coluna |
| `/fcq/dimensoes` | Nove dimensões originais e oito depositadas |
| `/fcq/itens` | 36 enunciados bilíngues, vínculo aproximado ou indisponível |
| `/fcq/distribuicao-respostas` | Frequências dos sete pontos entre respostas válidas |
| `/fcq/estatisticas-descritivas` | Média, mediana, DP amostral e extremos por medida |
| `/fcq/escores-depositados` | Frequência marginal por escore e dimensão |
| `/fcq/ranking-dimensoes` | Ordenação pelas médias marginais e percentual com escore ≥6 |
| `/fcq/cruzamentos` | Agregados exploratórios da base bruta, por item e um estrato |
| `/fcq/qualidade-dados` | Contagens de qualidade separadas por planilha |
| `/fcq/dicionario` | 90 campos das tabelas, 78 das visões e 51 campos lógicos |
| `/fcq/auditoria` | Evidências e divergências, com notas individuais agrupadas por tema |

As listas usam `limite` e `offset`; a ordenação, quando disponível, é documentada por rota. Use `item=FCQ%2329` ou `item=fcq_29`, e IDs de dimensão como `orig_sensorial` ou `dep_4`. Exemplos:

- `/fcq/distribuicao-respostas?item=FCQ%2317&limite=7` retorna 519 respostas válidas, cinco ausentes e uma inválida em 525 registros.
- `/fcq/cruzamentos?sexo=1&item=FCQ%2329&dimensao=orig_sensorial` retorna o agregado do estrato e item, com o rótulo do item marcado como aproximado.
- `/fcq/escores-depositados?dimensao=dep_1` retorna 523 escores presentes e dois ausentes. `sexo=1` nessa rota recebe HTTP 422.
- `/dicionario?base=fcq` inclui tabelas e visões. O campo legado `tabelas` do resumo conta relações. Use `tabelas_fisicas` e `visoes` para separar os objetos. Com as quatro fontes, são 41 tabelas físicas e 10 visões, com 529 campos.

## Interpretação e proteção

Os 525 registros brutos e as 525 linhas de médias são representações do mesmo depósito com pareamento analítico incompatível. Os escores depositados são disponibilizados somente como marginais. Cruzamentos usam exclusivamente a planilha bruta. A amostra de conveniência de Limeira, SP, descreve motivações gerais de escolha alimentar. A base não mede preferências específicas por lácteos nem sustenta representatividade nacional.

Para cruzamentos, use no máximo um dos parâmetros `sexo`, `faixa_etaria`, `estado_civil`, `filhos`, `escolaridade` e `renda`, combinado com item, dimensão ou estado do vínculo quando disponível. Use `estrato` para paginar uma dimensão demográfica inteira ou indique o código de um grupo dessa dimensão. Os filtros demográficos usam códigos originais do XLS e faixas etárias `<18`, `18–34`, `35–59`, `60+` e `ausente`. As divergências com o Codebook permanecem documentadas e renda fica em faixas de salários mínimos.

O perfil agrega idade em faixas e omite grupos com menos de cinco pessoas. Dos 972 cruzamentos na visão SQLite, a API omite grupos com menos de cinco respostas válidas. Quando uma variável de perfil ou partição item–estrato tem grupo omitido, a API também suprime o grupo elegível de menor base, com desempate pelo código. Aplica as duas regras antes de filtros e paginação, sem informar o tamanho de cada célula omitida. No acervo homologado, 108 grupos foram omitidos pelo limite mínimo e 108 pela regra complementar. A API devolve 756 cruzamentos. Não são oferecidas combinações de dimensões demográficas. A política impede recuperar uma única categoria omitida por simples subtração dentro de uma partição publicada. Ela não oferece garantia de anonimato contra cruzamento com informação externa. A API agrupa notas individuais por tema, omite as contagens temáticas abaixo de cinco e evita repetir na auditoria a distribuição etária protegida. Nos descritivos do perfil, os extremos de idade são omitidos. Identificadores e coordenadas de registros permanecem no ambiente local. Os arquivos-fonte e exportações de microdados ficam fora das rotas.

`n_base` inclui respostas inválidas e ausentes quando aplicável; `n_validos` informa o denominador efetivo. Escores sem valor têm percentual nulo na distribuição. O desvio-padrão amostral usa `n_validos − 1`. Frequências marginais e números de qualidade preservam os totais das planilhas e não mesclam participantes, respostas e escores de origens diferentes.

Se faltar o SQLite, as rotas FCQ retornam HTTP 503, o catálogo sem filtro continua com as demais fontes e a visão geral registra a indisponibilidade. A visão geral reconhece a fonte em seus metadados. O dashboard oferece o FCQ no seletor de fontes de Comportamento e percepções. A página inicial exibe a referência bibliográfica nos dois modos e consulta o inventário do FCQ apenas no modo local.
