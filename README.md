# BioDessert-DataHub

Projeto de estágio da Frente C — Aquisição e Mercado. A plataforma explora aquisições, despesas e perfil socioeconômico das unidades de consumo na POF 2024–2025 do IBGE. As evidências de Freire e a análise de avaliações autorizadas continuam acessíveis.

A [homologação 3.1.0](docs/homologacao-3.1.0.md) registra o estado da entrega. Para integrar outra frente, consulte o [guia da API](docs/guia-api-frente-c.md).

## Instalar

Peça à responsável acesso ao [repositório privado](https://github.com/gabriellamacedoc/BioDessert-DataHub). Com Git e Python 3.14 instalados, execute:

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

Abra o [dashboard](http://127.0.0.1:8007/), o [Swagger](http://127.0.0.1:8007/docs), o [ReDoc](http://127.0.0.1:8007/redoc) ou o [OpenAPI](http://127.0.0.1:8007/openapi.json).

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

Com a prévia local ativa em `127.0.0.1:8008`, execute `.venv/bin/python -B tests/verificar_dashboard.py` para validar a interface no Chrome. Caso o executável esteja em outro caminho, indique-o em `CHROME_BIN`. O teste usa subprocessos temporários para verificar o modo público e uma falha parcial. As capturas são gravadas na área local ignorada `data/previa-etapa5/`.

## API 3.1.0

O Swagger apresenta as rotas e os filtros do modo selecionado. Parâmetros desconhecidos, repetidos e valores fora do domínio recebem HTTP 422. Combinações de valores válidos sem ocorrência recebem HTTP 200 com resultado vazio. A paginação usa ordenação determinística pelo identificador local.

O catálogo unificado está em `GET /dicionario` e aceita filtros `base`, `tabela`, `dimensao` e `prioridade`. O modo local oferece o catálogo completo e o modo público apresenta as fichas agregadas de Freire. A documentação descreve as regras de preenchimento e a exportação local em CSV. [Catálogo de variáveis](docs/catalogo-variaveis.md)

A camada analítica local de Freire está em `/freire/*` e oferece evidências temáticas, versões em conflito e hipóteses de desenvolvimento para a Frente C. A consulta agregada `GET /preferencias` mantém o mesmo contrato nos dois modos. [Camada analítica de Freire](docs/freire-camada-analitica.md)

A camada analítica local da POF está em `/pof/analitica/*` e distingue valor de aquisição, desembolso monetário, ocorrência ponderada e suporte amostral. [Indicadores analíticos da POF](docs/pof-camada-analitica.md)

A visão geral local está em `GET /frente-c/visao-geral`. O Swagger organiza as rotas em seis grupos da Frente C. O guia reúne consultas prontas, unidades, filtros e o mapeamento para o dashboard e exemplos de integração em Python e JavaScript. [Guia da API da Frente C](docs/guia-api-frente-c.md)

Rotas de exploração local.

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

A suíte de homologação usa o SQLite da POF e a base de evidências locais. Confira o [relatório de homologação](docs/homologacao-3.1.0.md).

## Autoria

Maria Gabriella Macedo.
