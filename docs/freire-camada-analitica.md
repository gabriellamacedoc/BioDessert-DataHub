# Camada analítica de Freire para a Frente C

A camada lê em modo somente leitura as dez tabelas e 84 registros de Freire et al. Cada linha tem uma ficha canônica identificada por `freire:<tabela>:<id>`. Os resultados, estados e referências originais continuam disponíveis em `GET /preferencias`. O objeto do artigo é iogurte funcional e as aplicações propostas para sobremesas são hipóteses de desenvolvimento. [Artigo de Freire et al.](https://doi.org/10.1016/j.foodres.2025.117874)

As rotas `/freire/*` estão disponíveis **no modo local**. A documentação do acervo informa que os dados subjacentes são disponibilizados mediante solicitação e que as condições de reutilização dos microdados não foram confirmadas. A camada processa somente os agregados já disponíveis e a divulgação pública continua limitada ao contrato existente. O Swagger público não inclui as novas rotas.

## Rotas e filtros

| GET | Entrega |
|---|---|
| `/freire/resumo` | Ficha do estudo, amostra analítica, recrutamento, instrumento, período, totais e limitações |
| `/freire/evidencias` | Fichas originais qualificadas, com filtro temático |
| `/freire/sabores` | Dez sabores da Tabela 2, com ordenação por frequência |
| `/freire/ingredientes-funcionais` | Aditivos selecionados, com contagens exatas e aproximações preservadas |
| `/freire/motivacoes` | Motivo principal citado e resultados das demais opções |
| `/freire/barreiras` | Destaques do texto e estimativas da Figura 4C |
| `/freire/habitos` | As duas versões da frequência de consumo declarada de iogurte |
| `/freire/perfil-demografico` | Gênero, estado civil, faixa etária, região e escolaridade com versões próprias |
| `/freire/classes-tematicas` | Oito classes e percentuais de participação no corpus |
| `/freire/qualidade` | Quatro estados, referências para as versões e todos os registros conflitantes |
| `/freire/aplicacoes` | Oito aplicações, referências canônicas e hipóteses a validar |
| `/freire/indicadores` | Definições da camada derivada e vínculos aos nomes originais do catálogo |

`/freire/evidencias` aceita `dimensao`, `tipo_medida` e `estado_validacao`. As rotas de tema fixo aceitam os dois últimos. `/freire/sabores` aceita também `ordem=fonte`, `frequencia_desc` ou `frequencia_asc`. Empates preservam a ordem da fonte e valores sem contagem aparecem ao fim quando ordenados por frequência. Um filtro válido sem resultados devolve lista vazia e HTTP 200. Filtros inválidos, repetidos ou desconhecidos recebem 422. Uma consulta que precisa do banco recebe 503 quando ele está indisponível.

As dimensões aceitas são `perfil_dos_participantes`, `preferencias_de_sabores`, `ingredientes_funcionais`, `motivacoes_de_consumo`, `barreiras_de_consumo`, `habitos_declarados`, `caracteristicas_sensoriais`, `necessidades_e_percepcoes`, `classes_tematicas`, `evidencias_qualitativas` e `limitacoes_cientificas`. A ficha metodológica pode ser selecionada por `estudo`. As dimensões transversais reutilizam os mesmos identificadores das fichas de origem. As sínteses qualitativas são linhas originais do acervo e incluem referências aos resultados já registrados. Grupos, versões e aplicações referenciam as fichas por ID.

## Como interpretar os resultados

- `unidade_original` reproduz a unidade da extração. `tipo_medida` identifica o papel analítico, como contagem de participantes, de menções ou de seleções. A categoria de seleções indica perguntas com opções apresentadas, preservando “menções” quando essa é a unidade registrada. Ela não pressupõe o número de pessoas únicas ou a multiplicidade de respostas.
- `valor_exato` é a contagem transcrita da versão indicada. `valor_aproximado` vem do texto ou da leitura da figura. `origem.suporte` distingue esses casos. Para preço, o texto confirma a posição como principal barreira e a contagem de cerca de 71 vem da figura. Para saúde intestinal, a aproximação de quase 90 vem do próprio texto.
- `denominador` e `origem_denominador` ficam nulos quando a base da medida é indisponível. Nenhum percentual é calculado com o total de participantes, de menções ou de palavras como substituto. `percentual_publicado` preserva o valor original quando disponível. Para as oito classes, a unidade é percentual do corpus textual classificado.
- `margem_editorial` corresponde à leitura visual de algumas barras e usa a unidade da contagem. Ela não é uma medida de erro amostral ou intervalo de confiança.
- Os 84 registros mantêm os estados originais: 44 conferidos, 13 aproximados, 21 conflitantes e 6 indisponíveis. Escolaridade mantém seis resultados de texto e seis aproximações da figura. Hábitos mantém três contagens em métodos e três em resultados. Na seção de métodos a base registrada é 177. A versão dos resultados tem denominador indisponível. Os três registros conflitantes restantes são notas metodológicas.
- Cada ficha oferece um link de consulta a `/dicionario` e os nomes técnicos usados. `/freire/indicadores` documenta a contagem por estado, a ordenação de sabores, os destaques de opções, a leitura do corpus e o agrupamento de versões como operações da camada derivada. Essas definições são contabilizadas separadamente dos 255 pares tabela–campo originais.

## Exemplos de respostas

Recorte da ficha de `GET /freire/sabores?ordem=frequencia_desc`:

```json
{
  "id": "freire:preferencias_sabores:1",
  "variavel": "Morango",
  "valor_exato": 50,
  "valor_aproximado": null,
  "unidade_original": "menções",
  "tipo_medida": "contagem_de_mencoes",
  "denominador": null,
  "origem_denominador": null,
  "percentual_publicado": null,
  "estado_validacao": "Conferido no PDF"
}
```

Recorte da ficha de preço em `GET /freire/barreiras`:

```json
{
  "id": "freire:barreiras_consumo:1",
  "variavel": "Preço",
  "valor_exato": null,
  "valor_aproximado": 71,
  "margem_editorial": 2,
  "estado_validacao": "Aproximado"
}
```

## Aplicação em sobremesas

A rota de aplicações apresenta sabor, textura e consistência, ingredientes funcionais, benefícios percebidos, praticidade, preço, açúcar e restrições alimentares, e formato e porção. Cada ficha separa o resultado observado, a interpretação, a possível aplicação, a hipótese e o dado adicional exigido para validá-la. As evidências retornadas são deduplicadas. Uma mesma ficha pode fundamentar mais de uma aplicação por referência.

A amostra por bola de neve tem concentração regional e demográfica. Resultados declarados e classes textuais apoiam hipóteses sobre atributos, sem medir aceitação sensorial, intenção de compra, preço-alvo, eficácia clínica ou tamanho de segmentos comerciais. Formato e porção são oportunidades de investigação apoiadas indiretamente pelo tema da praticidade.
