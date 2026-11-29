# Interface de pesquisa da Frente C

A interface isolada mantém a API 2.2.0 e usa o catálogo v2.1, o estudo histórico de Freire e a distribuição 2026.11.27. O menu abre uma seção por vez. Endereços como `/dashboard/#pesquisas/2`, `/dashboard/#fontes/nhanes` e `/dashboard/#fontes/dicionario` são copiáveis. O botão Voltar do navegador percorre o histórico da navegação.

| Seção | Dados e rotas | Leitura |
|---|---|---|
| Visão geral | `/`, `/analises/estatisticas`, `/bases/resumo`, `/bases/ciencia` | Indicadores por origem. Os 609 registros e 559 pessoas do NHANES e as 128 avaliações são o contexto de origem. |
| Catálogo | `/produtos/`, detalhe por ID ou código e `/analises/estatisticas` | Filtros combinados de catálogo, ficha por grupos e ranking do catálogo completo com até 12 itens. |
| Composição | `/analises/estatisticas` com relevância e categoria | Média dos valores analíticos válidos. Cobertura = válidos divididos pelo total do recorte. O gráfico resume mínimo, quartis, mediana e máximo nas categorias com pelo menos cinco valores válidos. Os quantis usam interpolação linear. |
| Pesquisas | `/bases/ciencia`, `/evidencias/resumo` e comparação de sabores | Resultados por estudo, etapa, produto, grupo e unidade. Os filtros de estudo e unidade usam a API; os demais filtram a seleção carregada. |
| Consumo | `/bases/consumo` e `/bases/resumo` | Linhas alimentares, pessoas por código e média aritmética por linha do NHANES. A POF aparece por metadados, sem valores candidatos. |
| Mercado | `/bases/mercado` e `/bases/catalogo` | Ofertas do varejo online e catálogo complementar. Preços por 100 g usam massa documentada. |
| Avaliações | `/bases/avaliacoes` e `/bases/resumo` | Menções por tema e total de avaliações da categoria. Uma avaliação pode mencionar mais de um tema. |
| Oportunidades | Metadados de curadoria auditados | Estrutura da ficha e contagens de hipóteses e protocolos, sem divulgar as fichas locais. |
| Fontes | Fichas resumidas e `dicionario.json` | Referências cruzadas, restrições e 339 campos por base/tabela com cobertura do snapshot. |
| Qualidade | Estatísticas, catálogo, distribuição e dicionário | Seis alertas, duas correções, ausências e cobertura. |
| Versões | `/`, `/bases/resumo` e histórico documentado | Separa a API, o catálogo, a distribuição e as candidatas. |

## Proveniência e limites

Os 15 perfis científicos contextualizam unicamente os estudos com resultados na distribuição estável. Os metadados resumem a bibliografia e as amostras registradas na trilha de curadoria. As fontes originais permanecem no resultado. Denominadores e escalas ausentes continuam ausentes. Resultados conflitantes de Freire são apresentados como tal. Os cenários metodológicos não são combinados na interface.

O dicionário foi reduzido a campos dos três bancos autorizados. Seu JSON contém metadados e contagens de presença, sem caminhos dos arquivos, valores individuais ou inventário de backups. Os limites de acesso e redistribuição aparecem nas fichas de fonte. A seção de fontes e os totais de referência ficam ocultos quando o ambiente informa um catálogo ou manifesto de demonstração.

A identificação institucional do cabeçalho continua “FACEPE / Frente C”. O README mantém a redação do commit remoto. A decisão editorial sobre alinhar os dois textos permanece pendente.

## Pré-visualização local

A implantação estável atende em `http://127.0.0.1:8000/dashboard/`. A prévia usa outra porta e o próprio FastAPI na cópia isolada, sem novas dependências. Use o Python 3.14 do ambiente existente. Defina `ORIGEM` como a raiz autorizada que contém os três componentes ativos e execute na raiz da cópia isolada:

```sh
BIODESSERT_DB_PATH="$ORIGEM/data/processed/curada_v2_1/biodessert_v2_1.db" \
BIODESSERT_EVIDENCIAS_DB_PATH="$ORIGEM/data/evidencias_cientificas.db" \
BIODESSERT_RELEASE_PATH="$ORIGEM/data/processed/estavel_20261127" \
"$ORIGEM/.venv/bin/python" -B -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Abra `http://127.0.0.1:8001/dashboard/` e `http://127.0.0.1:8001/docs`. Encerre o processo da prévia com Ctrl+C no terminal em que o iniciou. Os bancos são abertos pela API em modo somente leitura.

```sh
python -B -m scripts.regressao autocontido
python -B -m scripts.regressao historico --insumos DIRETORIO_AUTORIZADO
```

Os casos originais verificam o contrato de API e de arquivos estáticos. A homologação de interface usa o navegador com a prévia ativa. Os scripts e resultados locais estão em `.homologacao/` na cópia de trabalho.
