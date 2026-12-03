# BioDessert-DataHub

Projeto de estágio da Frente C — Aquisição e Mercado. A plataforma explora aquisições, despesas e perfil socioeconômico das unidades de consumo na POF 2024–2025 do IBGE. A área de preferências reúne evidências de Freire et al. e, no modo local, a pesquisa de Kowalska et al. sobre consumo, inovação e avaliação de iogurte.

A [homologação 3.1.0](docs/homologacao-3.1.0.md) registra o estado da entrega. Para integrar outra frente, consulte o [guia da API](docs/guia-api-frente-c.md).

## Instalar

Use o [repositório do projeto](https://github.com/gabriellamacedoc/BioDessert-DataHub) e solicite à responsável os arquivos locais necessários. Com Git e Python 3.14 instalados, execute:

```sh
git clone https://github.com/gabriellamacedoc/BioDessert-DataHub.git
cd BioDessert-DataHub
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

No Windows, use `py -3.14 -m venv .venv` e substitua `.venv/bin/python` por `.venv\Scripts\python.exe`. Para definir o modo no PowerShell, use `$env:BIODESSERT_MODO = "local"` antes do comando Uvicorn.

### Prévia agregada da POF

O JSON homologado acompanha o código. Abra o [painel agregado](http://127.0.0.1:8008/#mercado) ou o [Swagger](http://127.0.0.1:8008/docs).

```sh
BIODESSERT_MODO=publico .venv/bin/python -B -m uvicorn app.main:app --host 127.0.0.1 --port 8008
```

No PowerShell, defina `$env:BIODESSERT_MODO = "publico"` para essa prévia. Sem a cópia científica, **Preferências**, **Comportamento** e as consultas que dependem de Freire indicam indisponibilidade temporária. O agregado da POF continua disponível.

### Execução local completa

Para construir a POF a partir dos originais homologados, tenha `curl` instalado. O coletor usa HTTPS e verifica SHA-256. Se a equipe já forneceu os oito originais da revisão, coloque-os em `data/pof_2024_2025/originais/` e execute a mesma sequência para verificá-los e gerar o manifesto.

```sh
.venv/bin/python -m pip install -r requirements-pof.txt
.venv/bin/python -B scripts/coletar_pof.py
.venv/bin/python -B scripts/diagnosticar_pof.py
.venv/bin/python -B scripts/construir_pof.py
```

Solicite à responsável a **cópia agregada autorizada de Freire** por um canal restrito. Coloque o arquivo em `data/evidencias_cientificas.db` ou configure `BIODESSERT_EVIDENCIAS_DB_PATH`. Os originais, bancos, CSVs e backups ficam em `data/`, fora do Git. Se a POF já estiver preparada, use a cópia homologada em `data/pof_2024_2025/tratados/` ou aponte `BIODESSERT_POF_DB_PATH` para seu SQLite. As rotas abrem os bancos em modo somente leitura e informam HTTP 503 quando a fonte necessária está indisponível.

```sh
BIODESSERT_MODO=local .venv/bin/python -B -m uvicorn app.main:app --host 127.0.0.1 --port 8007
```

Prepare também a [base local de Kowalska](#preparar-kowalska) para habilitar suas consultas.

Abra o [dashboard](http://127.0.0.1:8007/), o [Swagger](http://127.0.0.1:8007/docs), o [ReDoc](http://127.0.0.1:8007/redoc) ou o [OpenAPI](http://127.0.0.1:8007/openapi.json).

### Preparar Kowalska

Solicite à responsável, por um canal restrito, a versão homologada de `kowalska.sqlite3` e `dicionario_de_dados.csv`. Coloque os dois arquivos em `data/kowalska/`. Solicite também o manifesto de hashes da entrega e compare os arquivos recebidos. No modo local, abra **Preferências → Kowalska** ou consulte [o resumo da pesquisa](http://127.0.0.1:8007/kowalska/resumo). O dicionário específico e a inclusão dos 106 campos no catálogo unificado dependem do CSV de metadados.

Para reproduzir a extração, solicite o pacote restrito com `montar.py`, `dicionario.py`, `transcricao.txt`, `testes_associacao.txt` e `test_base.py`. Coloque esses arquivos em `data/kowalska/` e obtenha o PDF original pelo DOI. Execute a geração em um diretório de revisão antes de substituir os dois arquivos locais já homologados:

```sh
.venv/bin/python data/kowalska/montar.py caminho/para/793.pdf --destino data/kowalska/revisao
```

O gerador verifica o SHA-256 do PDF e monta a base a partir da transcrição conferida. A versão usada nesta entrega contém transcrições embutidas no código de carga e permanece no pacote restrito. O código versionado da API e do site contém a lógica de consulta e apresentação. A planilha do depósito de microdados fica fora da preparação da base.

### Fonte, método e interpretação

Kowalska MK, Sołtysiak H, Feszterova M, Turek P, Zbikowska A. *Evaluation of a New Dairy Product with Potential Functional Properties*. Acta Poloniae Pharmaceutica – Drug Research. 2024;81(5):793–811. Publicado on-line em 14 de fevereiro de 2025. DOI `10.32383/appdr/196513`. © 2024 Polish Pharmaceutical Society. Tradução de rótulos, transcrição de agregados, estruturação relacional e anotações de auditoria são adaptações locais. [Artigo](https://doi.org/10.32383/appdr/196513) · [Licença do artigo, CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)

A pesquisa reúne um questionário eletrônico voluntário com **1.002 consumidores da amostra polonesa** em maio–junho de 2021, um painel treinado com **35 avaliadores** de uma formulação e ensaios físico-químicos. O questionário reporta testes de qui-quadrado, V de Cramér ou Phi e valores p por Monte Carlo quando publicados. A amostra não sustenta inferências representativas da população polonesa ou brasileira. O painel descreve o protótipo avaliado. O interesse em inovação é declarado, e o artigo não observou compra efetiva.

As Tabelas 1–8 fornecem percentuais por estrato publicado. A Tabela 9 distingue participantes de marcações, e a Figura 3 conserva percentuais com denominador não informado. Os resultados conflitantes são consultáveis com filtro explícito e ressalvas, entre elas a divergência das faixas etárias, os graus de liberdade da Tabela 8, o índice sensorial e a atribuição do pH 6,6. Consulte os estados e as bases antes de comparar valores.

O depósito citado na p. 796 tem DOI `10.58116/UEK/PUBLZH` e licença própria **CC BY-NC-ND 4.0**, distinta da licença do artigo. [Ficha do depósito](https://uek.rodbuk.pl/dataset.xhtml?persistentId=doi%3A10.58116%2FUEK%2FPUBLZH)

## Reprodução da POF

A revisão homologada corresponde aos hashes de 30/11/2026. O diagnóstico gera `data/pof_2024_2025/relatorio.md` e o manifesto necessário à construção. Se os arquivos do FTP mudarem, use uma cópia dos originais que corresponda ao manifesto versionado. [Originais do IBGE](https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/)

A construção valida o SHA-256 dos originais, lê os TXT por posição e preserva os códigos de oito dígitos. As chaves são `COD_UPA + NUM_DOM` para o domicílio, com `NUM_UC` para a unidade de consumo (UC) e `COD_INFORMANTE` para o informante. Os itens também usam `QUADRO + SEQ` dentro do módulo. O relacionamento das aquisições com a UC é muitos para um. O perfil agrega moradores por UC antes de juntar com o recorte. Linhas coletivas não recebem identificador de pessoa.

O SQLite contém sete tabelas. `aquisicoes` reúne 20.130 registros de 74 códigos em 13.013 UCs. `classificacao_incerta` mantém 636 registros de pudins ou sobremesas genéricas em separado. As outras tabelas guardam produtos, formas, domicílios, unidades de consumo e moradores. As UCs de toda a amostra fornecem o denominador das estimativas. CSVs de todas as tabelas, dicionário em CSV e JSON, resultado da validação, manifesto SHA-256 dos derivados e tabela nacional para o modo público ficam em `data/pof_2024_2025/tratados/`. As sentinelas de valor ignorado são convertidas para nulo com estado explícito. Os indicadores de imputação originais são preservados.


## Interpretar o painel

- **Registros na amostra** e **UCs com registro** são contagens sem ponderação. Uma UC pode aparecer em várias categorias. O total deduplica no nível da UC.
- **Despesa mensal total ponderada** usa o valor oficial deflacionado, anualizado pelo fator do registro, dividido por 12 e multiplicado pelo `PESO_FINAL` da UC. O valor de aquisições não monetárias está incluído quando o filtro de forma permite essas linhas.
- **Despesa mensal média ponderada por UC** divide o total pelo peso de todas as UCs no domínio de região, UF, situação e faixa de renda. UCs sem registros selecionados entram no denominador. Categoria, módulo e forma restringem o numerador. São estimativas pontuais do recorte analítico, sem intervalos de confiança. A memória de cálculo do IBGE está disponível nos originais.
- **Perfil amostral** usa as UCs com registro selecionado e os moradores vinculados para descrever composição e renda. O vínculo domiciliar não informa quem comprou ou ingeriu o produto.
- **Faixas de renda** são agrupamentos analíticos de renda bruta mensal da UC em reais. São até R$ 2 mil, acima de R$ 2 mil até R$ 4 mil, acima de R$ 4 mil até R$ 8 mil, acima de R$ 8 mil até R$ 16 mil e acima de R$ 16 mil. Renda ausente fica em grupo próprio.
- Não há microdados de ingestão pessoal nessa revisão, nem campos de quantidade física ou estabelecimento de aquisição. As categorias descrevem os códigos do IBGE, sem atribuição de funcionalidade ou efeito probiótico.

## Validação do dashboard

Com a prévia local ativa em `127.0.0.1:8008`, execute `.venv/bin/python -B tests/verificar_dashboard.py` para validar a interface no Chrome. Caso o executável esteja em outro caminho, indique-o em `CHROME_BIN`. Use `BIODESSERT_SITE_URL` para indicar outra porta. O teste verifica desktop e celular, o contrato público por HTTP e as falhas parciais da POF e de Kowalska com subprocessos temporários. Para salvar capturas, configure `BIODESSERT_CAPTURAS` com um diretório local de sua escolha.

## API 3.1.0

O OpenAPI expõe **54 operações no modo local** e **5 no modo público**. Com as três fontes preparadas, o catálogo local documenta **361 campos em 29 tabelas**.

| Fonte | Tabelas | Campos do catálogo | Escopo |
| --- | ---: | ---: | --- |
| POF/IBGE | 7 | 67 | 20.130 aquisições do recorte conservador, 636 registros de classificação incerta e tabelas de apoio |
| Freire et al. | 10 | 188 | 84 registros agregados ou documentais |
| Kowalska et al. | 12 | 106 | 306 resultados agregados, 43 registros auxiliares e 24 variáveis analíticas |

O Swagger apresenta as rotas e os filtros do modo selecionado. Parâmetros desconhecidos, repetidos e valores fora do domínio recebem HTTP 422. Combinações de valores válidos sem ocorrência recebem HTTP 200 com resultado vazio. A paginação usa ordenação determinística pelo identificador local.

O catálogo unificado está em `GET /dicionario` e aceita filtros `base`, `tabela`, `dimensao` e `prioridade`. O modo local oferece o catálogo completo e o modo público apresenta as fichas agregadas de Freire. A documentação descreve as regras de preenchimento e a exportação local em CSV. [Catálogo de variáveis](docs/catalogo-variaveis.md)

A camada analítica local de Freire está em `/freire/*` e oferece evidências temáticas, versões em conflito e hipóteses de desenvolvimento para a Frente C. A consulta agregada `GET /preferencias` mantém o mesmo contrato nos dois modos. [Camada analítica de Freire](docs/freire-camada-analitica.md)

A camada analítica local da POF está em `/pof/analitica/*` e distingue valor de aquisição, desembolso monetário, ocorrência ponderada e suporte amostral. [Indicadores analíticos da POF](docs/pof-camada-analitica.md)

A visão geral local está em `GET /frente-c/visao-geral`. O Swagger organiza as rotas em seis grupos da Frente C. O guia reúne consultas prontas, unidades, filtros e o mapeamento para o dashboard e exemplos de integração em Python e JavaScript. [Guia da API da Frente C](docs/guia-api-frente-c.md)

### Rotas locais de Kowalska

Todas usam `GET` e o prefixo `/kowalska`.

| Área | Sufixos |
| --- | --- |
| Estudo | `/resumo`, `/metodologia`, `/perfil-demografico` |
| Consumo e escolha | `/frequencia-consumo`, `/barreiras`, `/criterios-escolha`, `/motivacoes` |
| Preferências | `/tipos-iogurte`, `/preferencias-textura`, `/formas-consumo`, `/fontes-informacao`, `/qualidade-percebida` |
| Inovação e protótipo | `/interesse-inovacao`, `/ingredientes-desejados`, `/avaliacao-sensorial`, `/ensaios-fisico-quimicos` |
| Estatística e documentação | `/testes-associacao`, `/dicionario`, `/auditoria` |

As listas usam `limite`, `offset` e `ordem`. Os filtros por variável, categoria, estado, origem e estrato dependem da rota. Use uma dimensão demográfica publicada por consulta. Por exemplo, [consumo diário por sexo](http://127.0.0.1:8007/kowalska/frequencia-consumo?sexo=Woman&categoria=Every%20day&tabela=1) e [interesse em inovação com ressalvas](http://127.0.0.1:8007/kowalska/interesse-inovacao?estado_validacao=conflitante).

### Outras rotas de exploração local

| Rota | Uso |
| --- | --- |
| `GET /pof/aquisicoes` | Registros paginados do recorte conservador |
| `GET /pof/classificacao-incerta` | Registros paginados de pudins e sobremesas genéricas |
| `GET /pof/opcoes` | Valores aceitos nos filtros do dashboard |
| `GET /pof/categorias`, `/pof/despesas` | Contagens e despesas por categoria |
| `GET /pof/geografia`, `/pof/comparacoes-regionais`, `/pof/situacao-domiciliar` | Indicadores por UF, região ou área urbana/rural |
| `GET /pof/faixas-renda`, `/pof/formas-aquisicao` | Indicadores por renda ou forma |
| `GET /pof/indicadores`, `/pof/painel` | Totais e indicadores reunidos |
| `GET /pof/perfil` | Perfil amostral das UCs do recorte |
| `GET /pof/metadados`, `/fontes` | Proveniência, metodologia e dicionário |
| `GET /preferencias` | Dez tabelas e 84 registros de Freire et al. |
| `POST /avaliacoes` | Análise em memória de até 100 textos autorizados e desidentificados |

O modo público oferece `GET /pof/publico` com a tabela nacional fixa, `GET /pof/metadados` com as regras de divulgação e as rotas comuns `GET /preferencias`, `GET /fontes` e `GET /dicionario`. Arquivo agregado ausente ou inválido recebe HTTP 503.

Exemplo de consulta com filtros [aquisições rurais em Pernambuco](http://127.0.0.1:8007/pof/aquisicoes?uf=26&situacao=2&limite=5).

## Acesso e redistribuição

O IBGE identifica os downloads do FTP como públicos e descreve os microdados domiciliares de acesso público como desidentificados. A revisão consultada do FTP e o leia-me não explicitam uma licença própria de redistribuição do pacote ou de uma base derivada linha a linha. Originais, SQLite, CSVs e backup ficam na área local ignorada pelo Git. As rotas públicas da POF leem somente a tabela agregada. As rotas locais de consulta omitem as chaves de domicílio, UC e informante. [Diretório oficial do IBGE](https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/) · [Política de acesso a microdados do IBGE](https://www.ibge.gov.br/acesso-informacao/sala-de-acesso-a-dados-restritos.html)

## Estrutura

| Diretório | Conteúdo |
| --- | --- |
| `app/` | API FastAPI e dashboard |
| `scripts/` | Coleta, diagnóstico, construção e validação da base |
| `recursos/pof/` | Indicadores nacionais homologados e manifesto dos originais |
| `tests/` | Regressão da API, reconciliação estatística e controles de publicação |
| `docs/` | Metodologia e homologação |
| `data/` | Bases e artefatos locais, ignorados pelo Git |

## Testar

```sh
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -m unittest discover -s tests -v
```

A suíte de homologação usa as três bases locais. Com o pacote restrito de Kowalska e suas exportações conferidas em `data/kowalska/`, execute também `.venv/bin/python -m unittest discover -s data/kowalska -p 'test_*.py'`. Confira o [relatório de homologação](docs/homologacao-3.1.0.md).

## Autoria

Maria Gabriella Macedo.
