# Homologação local do BioDessert-DataHub 3.0.0

**Parecer** — homologado para execução local e para disponibilização técnica da tabela agregada no modo público. As rotas detalhadas ficam no modo local. A aplicação é executada localmente. O repositório distribui o código e os indicadores agregados aprovados.

## Correções

| Achado | Correção |
| --- | --- |
| Disponibilização de dados detalhados | `BIODESSERT_MODO` separa `local` de `publico`. O padrão é público. Nesse modo, o servidor sequer registra as rotas detalhadas e lê somente o JSON agregado para responder sobre a POF. |
| Reconstrução por filtros cruzados | A publicação usa uma única tabela nacional fixa, arredondada, com critérios de tamanho e dominância por domicílio. Os totais complementares, cruzamentos, séries sobrepostas e perfis ficam fora da publicação. |
| Falhas do SQLite | A API verifica integridade, colunas, chaves e índices do esquema e integridade referencial. Banco ausente, corrompido, incompatível ou falha de leitura retorna HTTP 503. Um arquivo substituído é conferido novamente. |
| Filtros inválidos | UF e categoria usam os domínios aceitos. Parâmetros desconhecidos, repetidos ou fora do domínio retornam HTTP 422. Uma combinação válida sem ocorrências retorna HTTP 200 com resultado vazio. O identificador local ordena a paginação. |
| Organização | Foi excluída a cópia local redundante do diagnóstico e removidos os caches antigos. O Git deixou de listar três worktrees cujos diretórios estavam ausentes. Os índices remanescentes estavam limpos, e os três commits permanecem nas respectivas branches. |
| Integridade e redistribuição | Checksums vigentes, manifesto de derivados e proteções no Git foram atualizados. Nenhum arquivo de dados, microdado ou backup está no índice. O backup histórico conserva o checksum original. |

As seis categorias da tabela pública passaram pelo mínimo de 100 domicílios e pelo máximo de 10% de contribuição individual nas duas medidas. A ausência de filtros e recortes sobrepostos evita isolamento de domicílios por subtração de respostas nessa publicação. A análise vale para a divulgação atual. A avaliação de novas revisões precisa considerar eventuais divulgações externas ou anteriores. [Metodologia e critérios de divulgação](metodologia-pof.md)

## Arquivos deste ciclo

| Grupo | Arquivos |
| --- | --- |
| API e configuração | `app/configuracao.py`, `app/parametros.py`, `app/main.py`, `app/consulta/rotas.py`, `app/routes/pof.py`, `app/services/pof.py`, `app/services/pof_publica.py` |
| Interface | `app/web/index.html`, `app/web/site.js`, `app/web/style.css` |
| Extração e artefatos | `scripts/construir_pof.py`, `scripts/pof_publica.py`, `data/checksums.sha256`, `data/pof_2024_2025/tratados/` com o dicionário atualizado, manifesto dos derivados e `publicacao.json` |
| Documentação e testes | `.gitignore`, `README.md`, `docs/metodologia-pof.md`, este relatório, diagnóstico inicial mantido somente no ambiente local, `tests/test_api.py`, `tests/test_auditoria.py`, `tests/test_modos.py` |
| Remoções locais | `data/pof_2024_2025/diagnostico.py`, checksum obsoleto `data/pof_2024_2025/verificacao_projeto.sha256`, caches obsoletos e metadados dos três worktrees ausentes |

## Validação

- **21 testes automatizados** — nove testes anteriores, cinco grupos independentes incorporados e sete novos grupos de homologação. A suíte compara indicadores e paginação com o SQLite, exercita falhas do banco, regras de parâmetros e exposição no modo público.
- **Chrome** — ambos os modos conferidos em 1280, 390 e 320 px. Foram validados 54 gráficos no modo local, os sete filtros em conjunto, paginação, navegação e o painel público com seis categorias, sem chamadas detalhadas.
- **POF** — os oito originais foram comparados com o manifesto e o backup. A leitura de conferência pelo layout SAS reproduziu cada linha. Permanecem 20.130 aquisições e despesas com 74 códigos e 13.013 UCs, além de 636 linhas incertas. São sete tabelas e 67 campos. As junções preservam as contagens. Os valores corrigidos conferíveis ficaram dentro de meio centavo do produto entre valor corrente e deflator.
- **Estatística** — a média ponderada mensal do recorte conservador segue em R$ 13,90 por UC do domínio Brasil. São estimativas pontuais, sem intervalo de confiança. A forma de aquisição distingue desembolso monetário, formas não monetárias e código sem classificação. Os dados descrevem aquisição e despesa.
- **Freire** — 84 registros em dez tabelas. O banco é idêntico ao backup, com SHA-256 `142a4ea2ad67e06747fa39aa232ee354c17d318675a884fa871869abc87db0c4`. Não há bases novas nem dependência das Frentes A e B.
- **Backup** — `data/backups/biodessert-antes-pof.tar.gz`, verificado por seu checksum histórico.

## Endpoints

| Modo | Rotas |
| --- | --- |
| Comum | `GET /preferencias`, `/fontes`, `/pof/metadados`, `/`, `/docs`, `/redoc` e `/openapi.json` |
| Público | `GET /pof/publico` |
| Local | `GET /pof/aquisicoes`, `/pof/classificacao-incerta`, `/pof/opcoes`, `/pof/perfil`, `/pof/painel`, `/pof/categorias`, `/pof/despesas`, `/pof/geografia`, `/pof/comparacoes-regionais`, `/pof/faixas-renda`, `/pof/formas-aquisicao`, `/pof/situacao-domiciliar`, `/pof/indicadores` e `POST /avaliacoes` |

[Dashboard local](http://127.0.0.1:8007/#mercado) · [Swagger local](http://127.0.0.1:8007/docs)
