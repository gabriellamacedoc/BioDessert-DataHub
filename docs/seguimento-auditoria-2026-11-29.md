# Seguimento da auditoria de 29/11/2026

O relatório original de fechamento documenta a entrega a partir de `fc88108`. O commit `2cae964fb31c791dc8bf973d3ea1b99db95c729a` registra a distribuição consolidada e é a ponta da main local. Ele coincidia com a main remota na primeira verificação de 29/11. A main remota avançou para `c072101773357a35f3ef8e093f5e6bd58f2be87d`, com uma mudança exclusiva na introdução do README. A preparação isolada adotou esse commit como base. Ambos registram Maria Gabriella Macedo como autora. A identificação do projeto permanece Frente C.

A API 2.2.0 serviu o catálogo comercial v2.1, com 298 produtos, e a distribuição estável 2026.11.27. Os 25 caminhos históricos e os dois caminhos adicionados pela consolidação responderam a consultas GET. O dashboard, seu JavaScript de consolidação e o Swagger retornaram HTTP 200. Os quatro bancos verificados passaram nas verificações SQLite de integridade e chaves estrangeiras. O SHA-256 do consolidado é `e44ec86bc48ae41ab24471d4f9d233b92ad54df8fe4e6fb47ec348af76d156c2`.

| Rota | Registros iguais às linhas do SQLite |
|---|---:|
| `/bases/ciencia` | 1.320 |
| `/bases/consumo` | 37 |
| `/bases/catalogo` | 11 |
| `/bases/mercado` | 8 |
| `/bases/avaliacoes` | 4 |
| Total | 1.380 |

## Regressão

| Cenário da auditoria anterior | Resultado |
|---|---|
| Exportação limpa | 38 casos executados, 15 aprovados, 7 falhas e 19 erros, incluindo 3 erros de preparação de classe |
| Exportação com bancos vazios de demonstração | 46 casos executados, 22 aprovados, 27 falhas e 14 erros, incluindo 2 erros de preparação de classe |
| Exportação com dados locais | 54 de 54 aprovados |
| Exportação com dados e os 20 arquivos locais | 64 de 64 aprovados |

A preparação acrescenta um modo autocontido com 14 casos aprovados e um modo histórico com os 64 casos originais aprovados. Ambos tiveram zero falhas, pulados e erros. A execução histórica sem insumos terminou com erro explícito de preparação. O modo autocontido protege contratos e regras com dados fictícios. A reprodução de valores e proveniência científicos reais continua condicionada aos insumos autorizados. O ensaio histórico não reconstitui a POF bruta nem verifica novamente as fontes externas. Consulte [os comandos e o inventário](reproducao-regressao.md).

## Classificação dos 20 arquivos

| Arquivo | Destino proposto |
|---|---|
| `docs/dicionario-evidencias-v2.md` | Documentação histórica v2 |
| `docs/dicionario-evidencias-v4.md` | Documentação histórica v4 |
| `docs/expansao-evidencias-v3.md` | Método histórico v3 e limites de acesso |
| `docs/expansao-evidencias-v4.md` | Método e piloto histórico v4, sujeito a revisão editorial |
| `docs/extracao-evidencias-v2.md` | Trilha de extração e ressalvas v2 |
| `scripts/ampliar_evidencias_v4.py` | Montador histórico v4, com entradas autorizadas separadas |
| `scripts/continuar_evidencias.py` | Montador histórico v3, com entradas autorizadas separadas |
| `scripts/evidencias_v2/esquema.sql` | Esquema histórico da v2 |
| `scripts/evidencias_v2/extracoes.py` | Local. Transcrições e sínteses a revisar |
| `scripts/evidencias_v2/mapa_pof.csv` | Local. Descrições de catálogos do IBGE a revisar |
| `scripts/evidencias_v3/extracoes.py` | Local. Agregados de fontes com permissões e conflitos a revisar |
| `scripts/evidencias_v3/pof.py` | Processamento histórico v3, sem dados incorporados |
| `scripts/evidencias_v4/esquema.sql` | Esquema histórico da v4 |
| `scripts/evidencias_v4/estudos.py` | Local. Agregados e atribuição por fonte a revisar |
| `scripts/evidencias_v4/mercado.py` | Local. Indicadores, hipóteses e material de terceiros a revisar |
| `scripts/evidencias_v4/ofertas.csv` | Local. Observações de varejo e condições de redistribuição a revisar |
| `scripts/expandir_evidencias.py` | Montador histórico v2, com entradas autorizadas separadas |
| `tests/test_continuacao_evidencias.py` | Três testes históricos da v3 |
| `tests/test_expansao_evidencias.py` | Quatro testes históricos da v2 |
| `tests/test_expansao_evidencias_v4.py` | Três testes históricos da v4 |

Os 14 arquivos propostos integram a preparação isolada. Os seis arquivos locais exigem revisão de atribuição e redistribuição antes de qualquer publicação. Os seis alertas do catálogo v2.1 continuam registrados na [nota de curadoria](base-curada-v2-1.md). As ressalvas e exclusões da distribuição permanecem nos manifestos e na auditoria. A preparação mantém as candidatas fora da seleção ativa e preserva as branches locais de auditoria e seus commits.
