# Guia da API da Frente C

A API do BioDessert-DataHub pode ser explorada pelo Swagger em `/docs` ou pelo ReDoc em `/redoc`. No servidor local, abra `http://127.0.0.1:8007/docs`. Escolha o grupo temático, abra uma consulta GET, clique em **Try it out**, preencha os filtros que desejar e clique em **Execute**. A resposta aparece na tela. Também é possível abrir uma rota GET diretamente no navegador. [Execução local e pública](../README.md)

O modo local oferece as análises detalhadas da POF e a camada científica de Freire. O modo público mantém a publicação fixa autorizada da POF, o acervo agregado de Freire e os metadados já disponíveis. A nova visão geral é local.

## Inventário por grupo do Swagger

Na tabela, `/pa/` abrevia `/pof/analitica/` **somente para leitura do inventário**. Todas as rotas listadas são GET, exceto o POST indicado.

| Grupo | Local | Público |
|---|---|---|
| Visão geral | `/frente-c/visao-geral`, `/pof/painel`, `/freire/resumo` | — |
| Consumo e mercado | `/pof/aquisicoes`, `/pof/classificacao-incerta`, `/pof/perfil`, `/pof/{indicador}`, `/pa/resumo-economico`, `/pa/categorias`, `/pa/produtos`, `/pa/monetariedade`, `/pa/ocorrencia`, `/pa/geografia`, `/pa/perfil-socioeconomico`, `/pa/contexto` | `/pof/publico` |
| Preferências dos consumidores | `/preferencias`, `/freire/sabores`, `/freire/ingredientes-funcionais` | `/preferencias` |
| Comportamento e percepções | `/freire/evidencias`, `/freire/motivacoes`, `/freire/barreiras`, `/freire/habitos`, `/freire/perfil-demografico`, `/freire/classes-tematicas`, `POST /avaliacoes` | — |
| Desenvolvimento de produtos | `/freire/aplicacoes` | — |
| Dados, fontes e metodologia | `/fontes`, `/dicionario`, `/pof/metadados`, `/pof/opcoes`, `/pa/qualidade`, `/pa/precisao`, `/pa/indicadores`, `/freire/qualidade`, `/freire/indicadores` | `/fontes`, `/dicionario`, `/pof/metadados` |

`/pof/{indicador}` aceita `categorias`, `despesas`, `geografia`, `comparacoes-regionais`, `faixas-renda`, `formas-aquisicao`, `situacao-domiciliar` e `indicadores`. As rotas de infraestrutura continuam nos dois modos: `/`, `/static/{path}`, `/docs`, `/docs/oauth2-redirect`, `/redoc` e `/openapi.json`.

O caminho novo é **`GET /frente-c/visao-geral`**. Os demais permanecem disponíveis nos mesmos modos. `/pof/categorias` e `/pof/despesas` são equivalentes. Os detalhes e agregados da POF anterior continuam para os consumidores atuais, inclusive `/pof/painel`. Em novas integrações, o resumo e os recortes tipados da POF permitem requisitar só o necessário. As rotas temáticas de Freire e `/freire/evidencias` reutilizam as mesmas fichas. O endpoint `/preferencias` mantém o acervo agregado completo. [POF analítica](pof-camada-analitica.md) · [Freire analítico](freire-camada-analitica.md)

## Exemplos de uso e filtros

| Objetivo | Consulta |
|---|---|
| Obter cartões nacionais e destaques das duas fontes | `/frente-c/visao-geral` |
| Comparar UFs do Nordeste | `/pof/analitica/geografia?dimensao=uf&regiao=Nordeste` |
| Listar cinco aquisições em área rural de Pernambuco | `/pof/aquisicoes?uf=26&situacao=2&limite=5&offset=0` |
| Ordenar os sabores pela contagem de menções | `/freire/sabores?ordem=frequencia_desc&tipo_medida=contagem_de_mencoes` |
| Explorar necessidades e percepções | `/freire/evidencias?dimensao=necessidades_e_percepcoes` |
| Consultar os campos originais de sabores | `/dicionario?base=freire&tabela=preferencias_sabores` |

**POF.** `uf`, `regiao`, `faixa` e `situacao` delimitam as UCs elegíveis. `categoria`, `forma`, `modulo`, e, nas rotas analíticas, `codigo_produto` e `contexto` selecionam as linhas usadas no numerador. O código oficial tem oito dígitos. `dimensao` define o agrupamento nas rotas que o admitem. Nos detalhes paginados, `limite` vai de 1 a 100 e `offset` pula registros. A instância pública não aceita esses filtros na tabela fixa.

**Freire.** `dimensao` seleciona temas em `/freire/evidencias`. As rotas temáticas aceitam `tipo_medida` e `estado_validacao`. Preserve a unidade original: uma menção ou uma seleção de opção não equivale automaticamente a um participante. O modo público continua com `/preferencias` sem filtros.

**Visão geral.** A consulta não aceita filtros. O resumo POF tem escopo nacional conservador e as fichas de Freire mantêm o universo do estudo ou do corpus. Os dois universos não são somados. Para refinar uma consulta, siga o caminho em `consulta_detalhada`. O guia lista os filtros por fonte, que não produzem cruzamentos entre bases.

### Como ler a resposta

O cartão referencia `fontes` para período, domínio, filtros e limitações comuns. A ficha do cartão fornece resultado, unidade, estado, denominador quando conhecido, metodologia e aplicação. O exemplo abaixo projeta alguns campos de dois cartões reais.

```json
[
  {
    "id": "aquisicao_media",
    "fonte": "pof",
    "resultado": 13.9,
    "unidade": "R$/UC/mês",
    "estado_resultado": "disponivel",
    "precisao_estatistica": "nao_determinada"
  },
  {
    "id": "preco",
    "fonte": "freire",
    "resultado": 71,
    "unidade": "menções",
    "denominador": null,
    "estado_resultado": "aproximado",
    "margem_editorial": 2
  }
]
```

- **Zero** é um valor quando a medida o sustenta. **Sem registros** indica ausência de linhas selecionadas. Se o domínio da POF existe, uma ocorrência sem registros pode corresponder a zero.
- **Indisponível** indica que falta a informação ou a fonte. Uma base que falha na visão geral é marcada como indisponível. A outra base continua sendo devolvida.
- **Aproximado** indica valor do artigo ou de leitura editorial de figura. A margem editorial não é intervalo de confiança.
- **Precisão não determinada** identifica estimativas pontuais da POF. A disponibilidade da estimativa e a validação da variância são estados distintos.

| HTTP | Leitura |
|---|---|
| 200 | Consulta válida, inclusive resultado vazio ou visão geral com uma fonte disponível |
| 404 | Rota ausente no modo ou caminho inexistente |
| 422 | Filtro inválido, repetido ou ausente do contrato |
| 503 | Fonte necessária indisponível. Na visão geral, ocorre quando ambas as fontes estão indisponíveis. |

O `POST /avaliacoes` mantém os erros específicos para tamanho, conteúdo e autorização. Consulte seu contrato no Swagger local.

## Dicionário e camadas de informação

| Camada | Onde consultar | O que representa |
|---|---|---|
| Campos originais | `/dicionario` | 255 pares tabela–campo no modo local, com 67 POF e 188 Freire |
| Variáveis analíticas e metadados técnicos | `/dicionario?prioridade=analitico_prioritario` ou `prioridade=tecnico` | Classificação de uso dos próprios campos, sem adicionar colunas |
| Indicadores derivados | `/pof/analitica/indicadores`, `/freire/indicadores` | Fórmulas, unidades e vínculos com os campos originais |
| Evidências científicas | `/preferencias`, `/freire/evidencias` | Registros e fichas existentes, com proveniência e estado editorial |
| Hipóteses de desenvolvimento | `/freire/aplicacoes` | Possibilidades a testar e informação adicional para validação |

No modo local, o cabeçalho `Link` de `/dicionario` aponta para os catálogos derivados com `rel="related"`. O filtro `base` determina os destinos. O Swagger também documenta os vínculos. O JSON do dicionário mantém `resumo` e `variaveis`, e os derivados seguem contabilizados à parte. [Catálogo de variáveis](catalogo-variaveis.md)

## Consumo pela próxima versão do dashboard

| Página | Modo local | Conteúdo autorizado no modo público |
|---|---|---|
| Início | `/frente-c/visao-geral` para cartões e links | `/pof/publico`, metadados autorizados |
| Consumo e mercado | `/pof/opcoes` para filtros. Resumo, categorias, produtos, geografia, contexto e perfil sob `/pof/analitica/` para gráficos e tabelas. Rotas de detalhe para paginação. | `/pof/publico` |
| Preferências dos consumidores | `/freire/sabores` e `/freire/ingredientes-funcionais` para gráficos e fichas | `/preferencias` |
| Comportamento e percepções | `/freire/evidencias`, `/freire/motivacoes`, `/freire/barreiras`, `/freire/habitos` e `/freire/classes-tematicas` | `/preferencias` |
| Oportunidades de desenvolvimento | `/freire/aplicacoes` para hipóteses e referências | Exibição das novas hipóteses não autorizada |
| Dados e metodologia | `/fontes`, `/pof/metadados`, `/dicionario` e as rotas de qualidade, precisão e indicadores derivados | `/fontes`, `/pof/metadados` e `/dicionario` no escopo público vigente |
