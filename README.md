# BioDessert-DataHub

Projeto de estágio da Frente C — Aquisição e Mercado. A plataforma reúne cinco fontes no modo local, com medidas e amostras próprias. **Aquisição e mercado** apresenta despesas e aquisições domiciliares da POF/IBGE. **Preferências** reúne as evidências de Freire e Kowalska sobre iogurte. **Comportamento e percepções** também apresenta o FCQ Brazil em modo local, com motivações gerais de escolha alimentar. A seção **Amazon Reviews 2023** apresenta produtos, avaliações agregadas e percepções sensoriais no modo local.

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

Prepare também as bases locais de [Kowalska](#preparar-kowalska) e [FCQ Brazil](#preparar-fcq-brazil) para habilitar suas consultas.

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

### Preparar FCQ Brazil

Solicite à responsável, por um canal restrito, os arquivos homologados `fcq.sqlite3` e `dicionario_de_dados.csv`. Verifique os hashes informados na entrega e coloque os arquivos em `data/fcq/`. Os agregados dependem do SQLite. O dicionário específico e os 168 campos adicionados ao catálogo unificado também dependem do CSV de metadados.

Para reconstruir a base, solicite pelo mesmo canal o pacote com `montar.py`, `exportar.py`, `esquema.sql`, `itens.tsv` e `test_base.py`. Obtenha os quatro arquivos do depósito pelo DOI. O gerador lê os XLS com pandas e xlrd e verifica os hashes dos originais. Ele foi validado com pandas 3.1.2, xlrd 2.0.2 e SQLite 3.50.4 com a função `sqrt()` disponível.

```sh
.venv/bin/python -m pip install pandas==3.1.2 xlrd==2.0.2
.venv/bin/python data/fcq/montar.py caminho/para/os/originais --destino data/fcq/revisao
```

Compare a saída com a versão homologada antes de substituir o SQLite e o dicionário locais. A aplicação faz leitura do banco. A interface está em **Comportamento e percepções → FCQ Brazil**. O [guia da API FCQ](docs/fcq-api.md) descreve as rotas, os filtros e os denominadores.

### Fonte e limites do FCQ

Da Cunha, D. (2021). *Food Choice motives in a Brazilian sample - Food Choice Questionnaire*. Mendeley Data, v2, DOI `10.17632/4g5t95nnxf.2`, licença **CC BY 4.0**. A v1 é citada no artigo de dados e os quatro arquivos têm os mesmos hashes nas duas versões. O projeto usa traduções dos enunciados, estrutura relacional, anotações de auditoria e agregações exploratórias. [Depósito](https://doi.org/10.17632/4g5t95nnxf.2) · [Licença](https://creativecommons.org/licenses/by/4.0/)

Marsola, C. M., Cunha, L. M., Carvalho-Ferreira, J. P. e da Cunha, D. T. (2020). *Factors Underlying Food Choice Motives in a Brazilian Sample: The Association with Socioeconomic Factors and Risk Perceptions about Chronic Diseases*. *Foods*, 9(8), 1114. Os mesmos autores documentam o depósito em *A dataset of food choice motives among adults consumers in Brazil: The use of Food Choice Questionnaire*, *Data in Brief*, 40, 107703, publicado on-line em 2021 com edição de 2022. [Artigo principal](https://doi.org/10.3390/foods9081114) · [Artigo de dados](https://doi.org/10.1016/j.dib.2021.107703)

A pesquisa transversal recrutou por conveniência na região de Limeira, SP, em 2019, com questionário presencial em papel. Descreve motivações gerais de escolha alimentar. A amostra não representa o Brasil, e o instrumento não mede demanda, compra efetiva ou preferência específica por lácteos. As planilhas têm 525 linhas de dados cada, mas seus escores não se reproduzem por `Id` a partir da planilha bruta. A API apresenta os escores como marginais e usa a planilha bruta nos cruzamentos exploratórios.

O perfil omite categorias com menos de cinco pessoas. Os cruzamentos omitem grupos com menos de cinco respostas válidas. Havendo omissão numa partição, aplica-se também supressão complementar ao menor grupo elegível, com desempate pelo código. A regra roda antes de filtros e paginação, deixando **756 dos 972 cruzamentos** consultáveis. A proteção reduz inferência por diferença, preservando as ressalvas sobre informação externa. As rotas FCQ são locais e entregam agregados. Arquivos originais, exportações individuais e SQLite ficam fora do Git.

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

Com a prévia local ativa, execute `BIODESSERT_SITE_URL=http://127.0.0.1:8007 .venv/bin/python -B tests/verificar_dashboard.py` para validar a interface no Chrome. Caso o executável esteja em outro caminho, indique-o em `CHROME_BIN`. Use `BIODESSERT_SITE_URL` para indicar outra porta. O teste verifica desktop e celular, o contrato público por HTTP e as falhas parciais da POF, de Kowalska e do FCQ com subprocessos temporários. Para salvar capturas, configure `BIODESSERT_CAPTURAS` com um diretório local de sua escolha.

## API 3.1.0

O OpenAPI expõe **78 operações no modo local** e **5 no modo público**. O catálogo homologado reúne **cinco fontes locais, 74 tabelas físicas, 23 visões e 860 pares relação–campo**. A homologação registrou **96 testes Python aprovados**. A fonte Amazon exige o SQLite local homologado. [API e metodologia da Amazon](docs/amazon-api.md).

| Fonte | Tabelas físicas | Visões | Campos | Dados usados | Disponibilidade |
| --- | ---: | ---: | ---: | --- | --- |
| POF/IBGE | 7 | 0 | 67 | Aquisições, desembolso, forma de obtenção, geografia, renda e composição da UC. São 20.130 registros conservadores e 636 de classificação incerta, além das tabelas de apoio. | Local e público com agregados nacionais da POF. |
| Freire et al. | 10 | 0 | 188 | 84 registros sobre perfil, hábitos, sabores, ingredientes, motivações, barreiras e percepções de iogurte funcional, com 177 participantes. | Local e público com resultados agregados de preferências e catálogo. |
| Kowalska et al. | 12 | 0 | 106 | 306 resultados agregados e 43 auxiliares sobre consumo, preferências, painel sensorial e ensaios físico-químicos. São 1.002 consumidores, 35 avaliadores e 24 variáveis analíticas no acervo. | Somente local. |
| FCQ Brazil | 12 | 10 | 168 | Perfil, itens brutos, escores marginais e auditoria. São 525 linhas por planilha, 36 itens e oito dimensões depositadas. O dicionário distingue 51 campos lógicos dos 168 campos documentados, divididos em 90 de tabelas e 78 de visões. | Somente local. |
| Amazon Reviews 2023 | 33 | 13 | 331 | Características comerciais de anúncios e análise automatizada de atributos sensoriais e experiências de consumo relatadas em avaliações. | Somente local. |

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

### Rotas locais do FCQ Brazil

As 14 consultas são GET sob `/fcq`. `/resumo`, `/metodologia`, `/questionario`, `/dimensoes` e `/itens` descrevem a pesquisa e o instrumento. `/perfil-socioeconomico`, `/distribuicao-respostas`, `/estatisticas-descritivas` e `/cruzamentos` ajudam a explorar respostas. `/escores-depositados` e `/ranking-dimensoes` expõem apenas agregados marginais. `/qualidade-dados`, `/dicionario` e `/auditoria` documentam qualidade e procedência. [Filtros e exemplos](docs/fcq-api.md)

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

A suíte de homologação usa as cinco bases locais. Com o pacote restrito de Kowalska e suas exportações conferidas em `data/kowalska/`, execute também `.venv/bin/python -m unittest discover -s data/kowalska -p 'test_*.py'`. Para o pacote FCQ, execute também `FCQ_ORIGINAIS=caminho/para/os/originais .venv/bin/python -m unittest discover -s data/fcq -p 'test_*.py'`. Confira o [relatório de homologação](docs/homologacao-3.1.0.md).

## Autoria

Maria Gabriella Macedo.
