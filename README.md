# BioDessert DataHub

API e painel da Frente C — Consumidor e Mercado do projeto de pesquisa. A API 2.2.0 e o dashboard usam, por padrão, a base curada v2.1 de produtos da Open Food Facts.

## Estrutura do projeto

- `app/` contém a API FastAPI e o dashboard estático.
- `scripts/` contém os fluxos de coleta, tratamento, curadoria, importação e geração de gráficos.
- `tests/` contém os testes de API, dados e processamento.
- `docs/` e `graficos/` reúnem a documentação, a metodologia e as figuras da pesquisa.
- `data/` contém o catálogo, as evidências, os snapshots e as exportações locais. Consulte o [procedimento de restauração](docs/restauracao-backup-local.md) para recuperar os arquivos necessários à execução e aos testes.

## Instalação e execução

Na raiz do clone, instale Python 3.14 e execute em macOS ou Linux:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.inicializar_demo data/demo
BIODESSERT_DB_PATH=data/demo/produtos.db \
BIODESSERT_EVIDENCIAS_DB_PATH=data/demo/evidencias.db \
BIODESSERT_RELEASE_PATH=data/demo/consolidado \
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

O modo de demonstração cria bancos **vazios**, com esquemas compatíveis. O comando de inicialização exige um diretório inexistente. No Windows, use `py -3.14 -m venv .venv`, ative com `.venv\Scripts\Activate.ps1` e defina as três variáveis com `$env:NOME="caminho"` antes do comando Uvicorn.

Abra o [dashboard](http://127.0.0.1:8000/dashboard/) e o [Swagger/OpenAPI](http://127.0.0.1:8000/docs). HTML, CSS e JavaScript são servidos pelo FastAPI na mesma origem.

### Executar com os dados reais

Obtenha estes três pacotes por um canal autorizado e mantenha os caminhos padrão ou exporte as variáveis de `.env.example`.

| Variável | Caminho padrão | Conteúdo |
|---|---|---|
| `BIODESSERT_DB_PATH` | `data/processed/curada_v2_1/biodessert_v2_1.db` | Produtos e composição nutricional do catálogo histórico |
| `BIODESSERT_EVIDENCIAS_DB_PATH` | `data/evidencias_cientificas.db` | Evidências históricas de Freire |
| `BIODESSERT_RELEASE_PATH` | `data/processed/estavel_20261127` | Pasta com `consolidado.db` e `manifesto.json` da distribuição 2026.11.27 |

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

O processo lê os bancos em modo somente leitura. Se o catálogo histórico estiver ausente, a partida falha. A ausência, incompatibilidade ou corrupção das bases de evidências e da distribuição consolidada retorna HTTP 503 nas consultas dependentes. A API e os arquivos estáticos do dashboard são executáveis em outro computador com o modo de demonstração do clone. Os dados reais exigem os arquivos autorizados.

Para validar um pacote montado, compare o SHA-256 de `consolidado.db` com `manifesto.json`, abra `/bases/resumo` e confirme a versão. Para retornar a uma distribuição anterior compatível, ajuste `BIODESSERT_RELEASE_PATH` e reinicie o processo. Os endpoints históricos continuam disponíveis por seus próprios arquivos de origem.

### Bases consolidadas

| Base | Variáveis e unidade de observação | Exposição |
|---|---|---|
| Ciência | Estudo, DOI, produto experimental, etapa, grupo, variável, valor, unidade, escala, denominador e localizador | Transcrições conferidas com fonte. Resultados conflitantes ou sem confirmação ficam fora. |
| Consumo | Código e descrição USDA, registros, pessoas no código e média amostral em gramas | Agregados descritivos dos recordatórios NHANES, Estados Unidos, sem identificadores individuais |
| Catálogo | Produto, marca, categoria, massa, GTIN quando comprovado, identificador da fonte e URL | Cadastro complementar separado do catálogo nutricional histórico |
| Mercado | SKU, preço em BRL, preço por 100 g, estabelecimento, canal, data, local, disponibilidade online e origem | Observações históricas de Recife com identificação e quantidade suficientes |
| Avaliações | Categoria, número de avaliações e produtos, menções a sabor, textura, preço e aceitação | Agregados de Amazon Reviews 2023, sem texto livre ou identificadores de conta |

O código e os esquemas acompanham o repositório. Bancos, PDFs, capturas de sites, extratos individuais, avaliações e auditorias locais ficam fora do Git. Consulte as condições de cada fonte antes de transferir qualquer pacote. O catálogo Open Food Facts segue ODbL. O [NHANES](https://www.cdc.gov/nchs/policy/data-user-agreement.html) é para uso estatístico sob o acordo NCHS. A distribuição local mantém as referências e hashes para a auditoria da ciência e dos demais recortes.

### Testes

A regressão autocontida usa bancos temporários com dados sintéticos:

```sh
python -B -m scripts.regressao autocontido
```

A regressão histórica usa os arquivos autorizados da pesquisa:

```sh
python -B -m scripts.regressao historico --insumos DIRETORIO_AUTORIZADO
```

Consulte o [inventário e as instruções de regressão](docs/reproducao-regressao.md) e a [nota de seguimento da auditoria de 29/11/2026](docs/seguimento-auditoria-2026-11-29.md).

## Reproduzir a base

Com o consolidado v2.0 e o SQLite de referência disponíveis, este comando recria o pacote v2.1 e preserva os IDs internos. Execute-o se a pasta de saída padrão ainda estiver ausente:

```bash
python -m scripts.curar_base_v21 --banco-origem data/biodessert.db
```

Se a pasta de saída já existir, restaure o SQLite do pacote ou gere outra cópia com `--saida` e selecione-a com `BIODESSERT_DB_PATH`. Para recuperar o consolidado a partir do JSON bruto, consulte [Distribuição e reconstrução dos dados](docs/dados-e-reproducao.md). A [nota da versão curada](docs/base-curada-v2-1.md) documenta as duas correções e os seis alertas pendentes.

As figuras da base ativa são geradas em uma pasta identificada pela versão dos dados. Para a v2.1, o destino padrão é `graficos/v2_1/` e inclui cálcio e sódio por categoria:

```bash
python -m scripts.gerar_graficos_v2
python -m scripts.gerar_graficos_v2 --relevancia "Escopo principal" --saida graficos/v2_1_principal
```

## API

| Rota GET | Conteúdo |
|---|---|
| `/`, `/fontes` | Versões da API e dos dados, dashboard, documentação e proveniência |
| `/produtos/` | Listagem filtrável, ordenada por ID. `limite` padrão 100, máximo 1.000, e `offset` padrão 0 |
| `/produtos/{id}`, `/produtos/codigo/{codigo_barras}` | Consulta individual, com código de barras textual |
| `/analises/resumo`, `/analises/marcas`, `/analises/ingredientes`, `/analises/completude` | Consultas da versão anterior |
| `/analises/estatisticas` | Todas as estatísticas do recorte |
| `/analises/estatisticas/{secao}` | Uma seção estatística do recorte |
| `/analises/comparacao-sabores`, `/analises/comparacao-ingredientes` | Comparações exploratórias entre o estudo e o catálogo do escopo principal |
| `/evidencias/estudos`, `/evidencias/estudos/{id}`, `/evidencias/resumo` | Cadastro de estudos e síntese das evidências agregadas |
| `/bases/resumo` | Versão consolidada, contagens, limitações e manifesto |
| `/bases/ciencia`, `/bases/consumo`, `/bases/catalogo`, `/bases/mercado`, `/bases/avaliacoes` | Consultas paginadas à distribuição consolidada |
| `/evidencias/{secao}` | Seções disponíveis em rotas próprias de demografia, sabores, ingredientes funcionais, motivações, barreiras, classes temáticas, hábitos, limitações e evidências qualitativas |

Em `/bases/{base}`, `limite` aceita 1 a 100 e `offset` começa em zero. A resposta contém `total`, `limite`, `offset` e `itens`. A ciência aceita `estudo` e `unidade`, consumo aceita `codigo_usda`, catálogo e avaliações aceitam `categoria` e mercado aceita `marca`. Parâmetros fora desses recortes retornam 422 e consultas válidas sem resultados retornam HTTP 200 com lista vazia.

Os novos endpoints estatísticos aceitam `relevancia` e `categoria_final` combinados. Use os valores de classificação armazenados, como `Escopo principal` e `Iogurte grego`. Seções disponíveis:

- Distribuição e marcas: `categorias`, `relevancia`, `ranking-marcas`.
- Composição: `nutricao`, `nutricao-por-categoria`.
- Frequências: `sabores`, `ingredientes-identificados`, `adocantes`, `microrganismos`, `prebioticos`, `alegacoes`, `alergenicos`.
- Cobertura e triagem: `qualidade`, `completude-detalhada`, `inconsistencias`.

Em `/produtos/`, os filtros de texto incluem nome, marca, categoria, categoria final, ingrediente, sabor e textura. Também há limites nutricionais, filtros por características funcionais e de rótulo, relevância, qualidade, completude mínima e status de validação. Os nomes, tipos e limites estão no Swagger. Os filtros de texto normalizam espaços, acentos e caixa. Parâmetros em branco são ignorados, `%` e `_` são literais, e limites nutricionais precisam ser finitos. A listagem e as estatísticas aplicam a mesma comparação em categoria final e relevância. `sem_lactose=false` e `alegacao_probiotica=false` selecionam registros marcados como menção não identificada. Registros sem informação ficam de fora de ambos os valores booleanos.

## Metodologia e fontes

- [Dicionário dos 90 campos de dados](docs/dicionario-dados.md)
- [Tratamento, classificação e limites científicos](docs/metodologia.md)
- [Verificação dos oito alertas nutricionais](docs/revisao-nutricional-v2.md)
- [Relatórios históricos](docs/historico/README.md)
- [Open Food Facts](https://world.openfoodfacts.org/) — catálogo de produtos, ODbL. [Documentação da API de busca](https://openfoodfacts.github.io/documentation/docs/Product-Opener/v2/search/get-search/)
- [Kowalska e Sołtysiak, v1](https://doi.org/10.58116/UEK/PUBLZH) — fonte catalogada no RODBUK, CC BY-NC-ND 4.0.

## Evidências científicas de consumidores

A API 2.2.0 mantém o catálogo de produtos v2.1 e lê `data/evidencias_cientificas.db`, com 84 registros agregados de Freire et al. (2026) em dez tabelas. Para reconstruir os arquivos locais:

```bash
python -m scripts.integrar_freire_2026
```

Consulte o [guia da integração e das limitações](docs/integracao-freire-2026.md). A etapa 34 confere os resultados no PDF e diferencia valores publicados, aproximados, conflitantes e indisponíveis. Os microdados individuais não foram integrados.

## Catálogo candidato v3.0

A [etapa de expansão](docs/expansao-candidata-v3.md) registra consultas, qualidade e reprodução da candidata separada. A API e o dashboard continuam usando a v2.1.

## Testes

```bash
python -m unittest discover -s tests -v
```

A suíte usa o banco padrão v2.1 e o snapshot de referência v2.0. Rode-a sem sobrescrever `BIODESSERT_DB_PATH`. Ela chama a aplicação FastAPI via ASGI e verifica filtros, paginação, valores ausentes, estatísticas, arquivos do dashboard e o catálogo de fontes. A suíte também reproduz as quatro etapas dos dados em diretório temporário e verifica migração, backup, reimportação, IDs e códigos duplicados em bancos temporários. O Git ignora os bancos, os dados brutos e os processados. Para reproduzir a versão em outra máquina, disponibilize o snapshot bruto ou o CSV consolidado licenciado antes de importar.
