# Catálogo de variáveis da Frente C

O BioDessert-DataHub 3.1.0 documenta **860 campos em 74 tabelas físicas e 23 visões**, com 67 campos da POF/IBGE, 188 de Freire et al., 106 de Kowalska et al., 168 do FCQ Brazil e 331 da Amazon Reviews 2023. O catálogo acrescenta metadados e estatísticas de coluna. Os nomes técnicos e valores dos bancos de origem são preservados.

## Fontes e escopo

| Base | Referência | Unidade dos dados tratados | Acesso ao catálogo |
|---|---|---|---|
| POF | POF 2024–2025, Primeiros Resultados, cópia local identificada no manifesto como revisão de 30/11/2026 | Linha de aquisição ou despesa, domicílio, unidade de consumo (UC), morador, produto ou forma | Local |
| Freire | *Food Research International* 223(1), 117874, 2026 | Ficha do estudo, resultado agregado, classe textual, síntese ou limitação | Local e público agregado |
| Kowalska | *Acta Poloniae Pharmaceutica – Drug Research* 81(5), 793–811, volume de 2024 | Resultado agregado, teste, base, procedência ou anotação de auditoria | Local |
| FCQ Brazil | Mendeley Data v2, DOI `10.17632/4g5t95nnxf.2` | Perfil bruto, resposta por item, escores depositados, indicadores derivados e auditoria | Local |
| Amazon Reviews 2023 | Grocery and Gourmet Food, piloto homologado da etapa 6 | Família, variante, avaliação, classificação, evidência ou agregado | Local |

O catálogo acompanha as colunas dos cinco SQLite. A Amazon inclui 33 tabelas e 13 visões. Os 168 campos do FCQ incluem 90 campos de tabelas e 78 de visões. Seus 51 campos lógicos são descritos em `/fcq/dicionario`. Os 106 campos técnicos, metodológicos ou de medida são distintos das 24 variáveis analíticas descritas em `/kowalska/dicionario`. [Artigo de Kowalska](https://doi.org/10.32383/appdr/196513) O pacote bruto da POF também contém campos e arquivos fora da aplicação, entre eles os pesos de replicação. Os 84 registros de Freire incluem uma ficha do estudo e 83 linhas agregadas ou documentais. [Manifesto POF](../recursos/pof/originais.json) · [Metodologia POF](metodologia-pof.md) · [Artigo de Freire](https://doi.org/10.1016/j.foodres.2025.117874) · [API e metodologia da Amazon](amazon-api.md)

## Consultar e exportar

A rota [`GET /dicionario`](/dicionario) retorna `resumo` e `variaveis`. O Swagger descreve os filtros e o modelo completo de cada ficha. Os filtros são combináveis e usam os códigos técnicos.

| Filtro | Valores ou formato |
|---|---|
| `base` | `pof`, `freire`, `kowalska`, `fcq`, `amazon` no modo local |
| `tabela` | Nome técnico exato, como `aquisicoes` ou `preferencias_sabores` |
| `dimensao` | Código da dimensão temática, conforme a tabela abaixo |
| `prioridade` | `analitico_prioritario`, `complementar`, `metodologico`, `tecnico` |

Exemplo de consulta:

```text
GET /dicionario?base=freire&tabela=preferencias_sabores&dimensao=preferencias_sensoriais&prioridade=analitico_prioritario
```

O resumo conta campos e tabelas distintos na seleção autorizada e distribui os campos por base, dimensão e prioridade. Grupos sem resultados ficam fora das distribuições. Um filtro válido sem ocorrências retorna HTTP 200 e uma seleção vazia. Filtros inválidos, repetidos ou desconhecidos retornam 422. Uma base necessária à consulta que esteja indisponível ou incompatível retorna 503. Uma seleção de base única só consulta a base selecionada.

No modo público, o endpoint consulta apenas o SQLite agregado de Freire. Uma seleção da POF, de Kowalska, do FCQ ou da Amazon nesse modo retorna vazio. Se Kowalska, FCQ ou Amazon estiver indisponível no modo local, a consulta sem filtro mantém as outras fontes disponíveis. O campo legado `tabelas` conta relações. Com FCQ ou Amazon na seleção, `tabelas_fisicas` e `visoes` informam os tipos separadamente. As estatísticas internas da POF e o CSV completo ficam na área local. As rotas preexistentes mantêm seus contratos.

Para recalcular as contagens e exportar o CSV completo a partir da raiz do projeto:

```sh
.venv/bin/python -B -m scripts.exportar_catalogo
```

O arquivo `data/dicionario_unificado.csv` tem uma linha por combinação de base, relação e campo, com cabeçalho, codificação UTF-8 com BOM e a lista `categorias_ausencia` em JSON. No FCQ, o campo `limitacoes` começa com “Tabela SQLite.” ou “Visão SQLite.”, conforme o dicionário específico. A saída fica fora do Git e dos arquivos estáticos servidos pela API.

Após preparar uma fonte ou atualizar seu catálogo, execute o comando acima para atualizar a cópia local. O gerador consulta o mesmo serviço da API local e exige a presença de todas as fontes registradas no catálogo antes de substituir o CSV. Se a consulta retornar somente parte das fontes, o comando termina com erro e preserva a exportação anterior. Para reproduzir a versão auditada, use os bancos com os hashes do manifesto local.

## Como ler uma ficha

- `base`, `tabela` e `nome_tecnico` formam a chave da ficha. A origem inclui `fonte` e `campo_original`. Em Freire, esse último aponta para a seção, figura, tabela ou metadado editorial associado à extração. Em um campo derivado, indica a transformação ou classificação de origem.
- `nome_amigavel`, `descricao`, `tipo`, `unidade`, `dimensao` e `prioridade` permitem encontrar e comparar campos com o mesmo papel. O tipo é a declaração da coluna no SQLite.
- `finalidade_analitica`, `aplicacao_frente_c` e `limitacoes` documentam como usar a informação. `nivel_acesso` indica `local` para POF, Kowalska e FCQ ou `agregado_publico` para Freire. A ficha contém estatísticas da coluna, sem exemplos de valores de microdados.
- `total` é o número de linhas da tabela. `ausentes` soma `nulos` e `textos_vazios`. O texto é vazio se não sobram caracteres depois de remover, das extremidades, espaço, tabulação, quebras de linha, tabulação vertical, avanço de página e espaço inseparável. `preenchidos` é a diferença entre o total e os ausentes. `percentual_preenchimento` usa duas casas decimais e é nulo para tabela vazia.
- `distintos` conta valores armazenados diferentes entre os preenchidos, com a semântica do SQLite. Nenhuma categoria, chave ou valor é normalizado para fazer essa contagem. `zeros_numericos` conta valor numérico igual a zero, que permanece entre os preenchidos. A contagem por coluna não deduplica chaves compostas.
- `categorias_ausencia` e `motivo_ausencia` descrevem o significado contextual das ausências observadas. A classificação é no nível do campo e pode listar mais de uma causa possível, sem distribuir linhas por causa. Ausência estrutural decorre da aplicabilidade do instrumento ou da medida. Informação indisponível decorre da falta de valor acessível ou publicado. Também há anotação ausente, valor ignorado na fonte e causa indeterminada.

### Exemplos de fichas

| Base e campo | Leitura e uso | Total | Preenchidos | Ausentes | Distintos |
|---|---|---:|---:|---:|---:|
| POF · `aquisicoes.valor_deflacionado_centavos` | Valor de aquisição deflacionado, em centavos de real. Base da estimativa de valor da categoria, incluindo formas não monetárias quando selecionadas. | Local | Local | Local | Local |
| POF · `formas_aquisicao.monetaria` | Classificação monetária. O zero indica aquisição não monetária. “Outra” tem classificação nula. | Local | Local | Local | Local |
| POF · `produtos.subgrupo_ibge` | Subgrupo oficial de alimentação. Distingue ausência estrutural representada por texto vazio. | Local | Local | Local | Local |
| Freire · `preferencias_sabores.frequencia_absoluta` | Frequência transcrita da Tabela 2, em menções. Orienta a seleção de sabores para teste. | 10 | 10 | 0 | 8 |
| Freire · `preferencias_sabores.denominador` | Base do resultado não publicada. Sem cálculo de participação no conjunto dos respondentes. | 10 | 0 | 10 | 0 |

As estatísticas POF das fichas estão disponíveis na API local e no CSV completo.

## Prioridade para a Frente C

| Prioridade | Campos | Uso |
|---|---:|---|
| `analitico_prioritario` | 47 | Comparar categorias, aquisição e contexto. Selecionar hipóteses de sabores, ingredientes, motivações e barreiras. |
| `complementar` | 30 | Contextualizar perfil, hábito, percepção, evidência qualitativa e classificações de apoio. |
| `metodologico` | 621 | Documentar instrumentos, pesos, fontes, conflitos, cobertura e medidas indisponíveis. |
| `tecnico` | 162 | Relacionar e rastrear registros. Estes campos ficam separados da leitura de mercado pelo filtro de prioridade. |

| Dimensão | Código | Campos |
|---|---|---:|
| Produtos e categorias | `produtos_e_categorias` | 7 |
| Aquisição | `aquisicao` | 6 |
| Mercado e contexto econômico | `mercado_e_contexto_economico` | 4 |
| Perfil socioeconômico | `perfil_socioeconomico` | 1 |
| Distribuição geográfica | `distribuicao_geografica` | 2 |
| Perfil demográfico | `perfil_demografico` | 9 |
| Preferências sensoriais | `preferencias_sensoriais` | 3 |
| Ingredientes funcionais | `ingredientes_funcionais` | 4 |
| Hábitos declarados | `habitos_declarados` | 4 |
| Motivações | `motivacoes` | 3 |
| Barreiras | `barreiras` | 3 |
| Percepções | `percepcoes` | 28 |
| Evidências qualitativas | `evidencias_qualitativas` | 3 |
| Metodologia e qualidade | `metodologia_e_qualidade` | 621 |
| Campos técnicos | `campos_tecnicos` | 162 |

## Interpretação científica

| Conceito | O que o catálogo documenta |
|---|---|
| Aquisição | A POF registra obtenção ou despesa associada ao item, na caderneta coletiva ou na despesa individual. Pode incluir compra, doação, produção própria e outras formas. |
| Desembolso monetário | Aplica-se às formas monetárias. O valor total que inclui aquisições não monetárias representa valor de aquisição, com interpretação econômica distinta. |
| Consumo declarado | A frequência de iogurte em Freire é autodeclarada e tem versões conflitantes. Aquisição na POF não identifica ingestão efetiva. |
| Preferência declarada | Menções de sabores e escolhas de ingredientes no estudo ajudam a formular hipóteses. A amostra por bola de neve e a falta de denominadores específicos limitam a generalização. |
| Percepção | Associações textuais, motivos e barreiras descrevem o que participantes relataram. As classes se referem ao corpus textual, e a margem de leitura de figura é editorial. |
| Intenção de compra | Os bancos não têm medida de intenção de compra para uma sobremesa definida, quantidade física, preço unitário ou aceitação sensorial observada em teste de produto. |

A classificação incerta da POF mantém separadas as sobremesas cuja base láctea não foi confirmada para todo código. O catálogo preserva o valor publicado e a referência de Freire, com as ausências e divergências do material original.

## Prioridade para desenvolvimento de sobremesas

| Fonte | Campos | Prioritários | Complementares | Metodológicos | Técnicos |
| --- | ---: | ---: | ---: | ---: | ---: |
| POF/IBGE | 67 | 15 | 9 | 18 | 25 |
| Freire et al. | 188 | 13 | 21 | 135 | 19 |
| Kowalska et al. | 106 | 19 | 0 | 46 | 41 |
| FCQ Brazil | 168 | 0 | 0 | 134 | 34 |
| Amazon Reviews 2023 | 331 | 0 | 0 | 288 | 43 |

Em **Dados e metodologia → Dicionário**, os cartões mostram os campos por fonte. Os filtros de prioridade aplicam a classificação existente. Os campos metodológicos sustentam a leitura de denominadores, aproximações e condições de coleta. Os campos técnicos preservam o vínculo e a rastreabilidade.

Para selecionar sabores ou ingredientes para teste, consulte as menções de Freire junto à unidade e à referência. Para avaliar alcance econômico, compare categorias e formas de aquisição da POF. A combinação orienta hipóteses para teste sensorial e planejamento de pesquisa. Ainda faltam medidas de aceitação, intenção de compra e disposição a pagar para um protótipo definido. [Guia da API e contrato de evidências](guia-api-frente-c.md)
