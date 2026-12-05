# Amazon Reviews 2023 no modo local

A aplicação abre o SQLite homologado em `data/amazon_piloto/etapa6/amazon_reviews.sqlite` em modo somente leitura. Para apontar para outra cópia homologada, use `BIODESSERT_AMAZON_DB_PATH`. Se o acervo estiver ausente, indisponível ou incompatível, as rotas Amazon retornam HTTP 503. As demais fontes continuam disponíveis. A API pública não registra as rotas Amazon nem consulta esse SQLite para o catálogo.

## Consultas

Todas as rotas abaixo são GET. O Swagger, o ReDoc e o OpenAPI do modo local apresentam os filtros e o formato das respostas. As listas usam `limite` de 1 a 100 e `offset` a partir de zero. O campo `total` conta as linhas resultantes antes da paginação.

| Rota | Leitura |
|---|---|
| `/amazon/resumo` | Indicadores homologados, inventário e opções de filtro |
| `/amazon/metodologia` | Procedência, período, versões e limitações |
| `/amazon/produtos` | Famílias ou agrupamento por categoria e estado de curadoria |
| `/amazon/caracteristicas` | Marca, fabricante, ingredientes, composição, alegações, restrições e outros fatos comerciais, com campo de origem e natureza da extração |
| `/amazon/avaliacoes` | Contagem por nota, família, ASIN da variante ou ano, com base elegível |
| `/amazon/percepcoes` | Polaridade automatizada por atributo, categoria e universo de análise |
| `/amazon/experiencias` | Motivos, reclamações, sugestões e outros sinais identificados nos textos, agregados por tipo |
| `/amazon/beneficios` | Contagens de candidatos a benefícios percebidos com adjudicação individual |
| `/amazon/qualidade` | Métricas de validação, cobertura e auditoria de polaridade |
| `/amazon/dicionario` | Campos das 33 tabelas físicas e 13 visões, com cobertura e procedência |

O painel local agrupa as consultas em produtos e mercado, características funcionais, avaliações dos consumidores, percepções sensoriais, comportamento e experiências de consumo, e qualidade e metodologia. O filtro de revisão identifica se a avaliação passou por revisão individual. A polaridade exibida continua sendo o resultado automatizado da etapa 5. As categorias de produto podem se sobrepor. Nas análises de avaliações, a categoria vem do rótulo primário da família. Um ASIN pode coincidir com o identificador da família. As evidências correntes da etapa 5 ficam separadas da extração histórica.

Os preços históricos estão em USD. As avaliações comerciais podem refletir entrega, conservação ou variantes, e a amostra não representa necessariamente consumidores brasileiros. Alegações comerciais são declarações e benefícios percebidos são relatos. A polaridade automatizada e as notas comerciais não substituem testes sensoriais controlados, e os relatos não estabelecem eficácia clínica. Os dados Amazon e suas saídas permanecem locais. A divulgação de dados ou derivados depende de autorização de redistribuição.

## Bases das contagens

| Consulta | Como interpretar a base |
|---|---|
| Famílias por categoria | `denominador_n` conta as famílias distintas no recorte de curadoria. Os rótulos podem se sobrepor. |
| Avaliações | `denominador_n` conta as avaliações recuperadas no recorte antes do filtro de nota. `elegiveis_n` conta as elegíveis para análise textual, e `duplicadas_n` conta as duplicatas exatas no grupo. |
| Percepções e experiências | `denominador_n` conta avaliações elegíveis da categoria, considerando o recorte e antes do filtro de atributo, polaridade ou tipo de sinal. O universo provável de produto usa a atribuição automatizada. |
| Candidatos a benefícios adjudicados | `denominador_n` conta avaliações com adjudicação na categoria e no recorte. A unidade é a avaliação no grupo de adjudicação. A base é seletiva e não permite estimar prevalência. |
| Validação | Precisão usa positivos previstos. Revocação usa positivos de referência. Na auditoria de polaridade, `denominador_n` conta decisões revisadas por atributo. A cobertura usa a base identificada na fonte quando disponível. |

O painel mostra a distribuição de todas as linhas que passaram pelos filtros, enquanto a tabela usa paginação. Os indicadores de processamento e revisão ficam em uma seção separada.

Em `/amazon/qualidade`, o campo `secao` distingue os três modelos documentados no OpenAPI. As linhas de `metricas` trazem medidas de validação e bases por versão, método e tema. As de `cobertura` preservam procedência e `dados_json`. As de `auditoria_polaridade` trazem contagens por atributo e resultado. As chaves anteriores da paginação permanecem disponíveis.

Execute a instância local em `127.0.0.1`. As rotas Amazon e as respostas locais com seus metadados no catálogo e na visão geral incluem `Cache-Control: no-store`.

## Homologação do acervo local

Os testes unitários da Amazon usam um SQLite sintético. Para comparar os resultados reais, indique um manifesto ignorado pelo Git. O manifesto contém `indicadores`, `inventario` e uma lista `consultas`, com `rota`, `query` e os totais esperados em `somas` para cada consulta. Use as contagens aprovadas na homologação local como referência independente da aplicação.

```sh
BIODESSERT_AMAZON_MANIFESTO=data/amazon_piloto/etapa6/manifesto_api_local.json \
  .venv/bin/python -B -m unittest discover -s tests -p 'test_amazon.py'
```
