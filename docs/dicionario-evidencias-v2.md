# Dicionário da candidata científica v2

O catálogo bibliográfico continua em `estudos_cientificos`. O ID inteiro identifica um estudo, inclusive quando só há URL oficial. DOI ignora maiúsculas na verificação de unicidade. Em estudos com mais de uma amostra, consulte as etapas para obter o tamanho aplicável. As outras nove tabelas da v1 mantêm todas as colunas e linhas de Freire et al. As extrações novas usam o modelo abaixo.

| Tabela | Chave e significado |
|---|---|
| `fontes_dados` | URL única, com tipo de artefato, código local, licença, acesso e SHA-256 do arquivo consultado. `estudo` nulo indica uma fonte externa para preparação, como a POF. Hash nulo indica que os bytes do arquivo não foram validados neste fluxo. |
| `amostras_estudo` | Chave `(estudo,codigo)`; país, população, unidade amostral, `n` reportado e origem. |
| `etapas_estudo` | Chave `(estudo,codigo)`, com referência à amostra própria do estudo, método e localização. Etapas analíticas podem reutilizar uma amostra. |
| `produtos_avaliados` | Chave `(estudo,codigo)`; categoria, descrição do produto ou formulação e origem. O código é local ao estudo. |
| `escalas_medicao` | Chave `(estudo,codigo)`; extremos e âncoras do instrumento. Uma distribuição percentual pode referenciar a escala de origem. |
| `resultados_agregados` | ID, estudo, etapa, produto, grupo, categoria, variável, estatística, valor, unidade, escala, denominador, fonte, localizador, método de extração, status e nota. Guarda demografia, hábitos, preferências, medidas sensoriais e instrumentais, intenções, barreiras e custos. Pode guardar disposição a pagar com unidade monetária e contexto do experimento. |
| `achados_qualitativos` | Síntese ou limitação textual, com estudo, etapa, fonte, origem, método e status. |
| `observacoes_comerciais` | Cotação ou oferta publicada, com data, praça, canal, produto, preço, moeda e quantidade de referência. Nesta carga, são preços unitários de ingredientes publicados. |
| `conjuntos_microdados`, `respostas_individuais` | Arquivo autorizado com versão, granularidade, dicionário e permissão; respostas reais endereçadas por conjunto, chave local, evento e variável. Ambas as tabelas estão vazias nesta carga. |
| `hipoteses_pesquisa`, `hipoteses_fontes` | Proposta testável, público-alvo, status e relações com os estudos que a motivaram. |
| `evidencias_extraidas` | Visão para exportação com amostra, tamanho, método experimental, DOI e limites da escala. |

`denominador` é o número aplicável ao resultado quando explicitamente identificado. `n_amostra` descreve a amostra da etapa e pode ser maior. Campos nulos representam dados indisponíveis ou inaplicáveis conforme a variável. `conferido` identifica transcrição de valor explícito ou síntese de material consultado. `conflitante` identifica divergência de valores, categorias, interpretação ou método. `aproximado` está reservado a estimativas sinalizadas. `dispersão ±` preserva a notação publicada, sem presumir que seja erro-padrão. `p <` guarda o limite superior publicado para o p-valor.
