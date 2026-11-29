# BioDessert-DataHub

Projeto de estágio sobre informações que podem orientar a concepção de sobremesas lácteas funcionais. A plataforma reúne o levantamento Open Food Facts v2.1, a consulta direta à mesma fonte, os resultados agregados de Freire et al. (2026) e uma ferramenta de análise de avaliações autorizadas.

## Executar

Use Python 3.14. Instale as dependências em um ambiente virtual e inicie uma única aplicação.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8006
```

Abra [a plataforma](http://127.0.0.1:8006/) ou [o Swagger](http://127.0.0.1:8006/docs). Para usar as duas referências locais, obtenha as cópias autorizadas com a responsável pelo projeto e use os caminhos abaixo. Também é possível indicar os arquivos com as variáveis de ambiente da tabela. Ambos são abertos em modo somente leitura.

| Referência | Caminho padrão | Variável de ambiente |
| --- | --- | --- |
| Open Food Facts v2.1 | `data/processed/curada_v2_1/biodessert_v2_1.db` | `BIODESSERT_DB_PATH` |
| Freire et al. (2026) | `data/evidencias_cientificas.db` | `BIODESSERT_EVIDENCIAS_DB_PATH` |

Uma cópia limpa inicia sem esses insumos. As rotas que dependem deles retornam 503 quando ausentes. A consulta externa, a metodologia e a análise de lotes continuam disponíveis.

## Usar a plataforma

- **Início** explica a contribuição e os limites das fontes.
- **Produtos e ingredientes** permite filtrar os 298 produtos e 85 marcas, consultar as fichas com 90 variáveis e identificador, ver a composição e consultar a Open Food Facts por categoria ou código de barras. O catálogo é fixo. Seus números descrevem o levantamento comercial.
- **Preferências dos consumidores** organiza os 84 registros em dez tabelas do estudo com 177 participantes. Compare as unidades, denominadores e notas por resultado. A divergência de frequência de consumo entre páginas continua em aberto.
- **Avaliações de consumidores** analisa até 100 textos autorizados e desidentificados por lote. Identifica menções e ocorrências lexicais em português e inglês. O método não avalia sentimentos, intenção real de compra ou representatividade. Os textos são processados em memória e não aparecem na resposta.
- **Dados e metodologia** reúne as duas fontes e o dicionário com a completude dos dados de referência.

## Consultas pela API

| Operação | Rota |
| --- | --- |
| Filtrar o catálogo local | `GET /produtos/?marca=exemplo&limite=5` |
| Buscar ficha local | `GET /produtos/{id}` ou `GET /produtos/codigo/{codigo_barras}` |
| Buscar na fonte externa | `GET /produtos/open-food-facts?categoria=iogurtes&limite=2` |
| Consultar código externo | `GET /produtos/open-food-facts/{codigo}` |
| Composição e frequências do catálogo | `GET /ingredientes` |
| Resultados agregados e notas do estudo | `GET /preferencias` |
| Analisar avaliações | `POST /avaliacoes` com `autorizacao`, `natureza` e `textos` |
| Fontes e dicionário | `GET /fontes` |

As rotas locais de produtos são do catálogo Open Food Facts v2.1. A consulta direta declara fonte, instante e estado de cada resposta. Campos em branco e alegações de rótulo exigem verificação antes de orientar conclusões.

## Acesso a avaliações

Nenhuma fonte externa de avaliações está integrada. O piloto consultado anteriormente identificou 128 avaliações vinculadas a 25 produtos em Amazon Reviews 2023. A autorização para redistribuir textos de usuários não foi confirmada. Os textos e os arquivos do piloto ficam fora da pasta ativa. A listagem de avaliações do Google Merchant exige autorização da conta e se limita às avaliações vinculadas à conta. A aplicação aceita lotes com permissão de uso, após desidentificação.

Fontes para a avaliação do acesso. [Conjunto Amazon Reviews 2023](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023), [esclarecimento dos mantenedores sobre licenciamento](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/discussions/1) e [requisitos de acesso do Google Merchant](https://developers.google.com/merchant/api/reference/rest/reviews_v1/accounts.productReviews/list).

## Testar

```sh
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -m unittest discover -s tests -v
```

Faker é usado exclusivamente na suíte, que gera textos fictícios e simula as respostas da Open Food Facts. A verificação dos bancos autorizados e as consultas reais à Open Food Facts são testes de homologação separados.
