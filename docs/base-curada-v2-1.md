# Base curada v2.1

A etapa 31 criou uma base derivada com os **298 produtos e 90 campos** do consolidado v2.0. A API 2.1.0 usa o SQLite curado por padrão. Para consultar a v2.0, inicie a API com `BIODESSERT_DB_PATH=data/biodessert.db`. O CSV, o JSON, o XLSX e o SQLite da v2.0 foram preservados.

## Alterações

| Código de barras | Produto | Campo analítico | Valor bruto preservado | Valor validado |
|---|---|---|---:|---:|
| `7898571520552` | Yorgus Grego Coco | `calcio_100g` | 80 | 0,080 g/100 g |
| `7891000244265` | Nestlé Morango 170 g | `sodio_100g` | 19,6 | 0,049 g/100 g |

Os dois campos analíticos estavam nulos na v2.0. A v2.1 preenche esses campos, atualiza o status e a observação nutricional dos dois registros e identifica todas as linhas com `versao_base=2.1`. Os campos `_original` foram preservados. O [registro de revisão nutricional](revisao-nutricional-v2.md) contém as fontes primárias e a justificativa.

Permanecem seis alertas. O sódio da Flamboyant foi observado em **mg/100 mL** e falta evidência para expressá-lo em g/100 g. O sódio do Molico e os açúcares adicionados de Vigor, Ovo Oreo, Suflair Duo e Danone Grego também permanecem pendentes. Seus campos analíticos continuam nulos.

## Comparação

| Indicador | v2.0 | v2.1 |
|---|---:|---:|
| Registros / campos de dados | 298 / 90 | 298 / 90 |
| Códigos únicos | 298 | 298 |
| Alertas pendentes | 8 | 6 |
| Completude média dos nove campos essenciais | 87,0623% | 87,0623% |
| Cálcio preenchido, base completa | 158 de 298 (53,02%) | 159 de 298 (53,36%) |
| Sódio preenchido, base completa | 215 de 298 (72,15%) | 216 de 298 (72,48%) |

| Nutriente e recorte | Média v2.0 | Média v2.1 | Registros válidos |
|---|---:|---:|---:|
| Cálcio, base completa | 0,149237 | 0,148802 | 158 → 159 |
| Sódio, base completa | 0,080022 | 0,079878 | 215 → 216 |
| Cálcio, escopo principal | 0,143299 | 0,142880 | 150 → 151 |
| Sódio, escopo principal | 0,052866 | 0,052847 | 194 → 195 |
| Cálcio, categoria iogurte grego | 0,161671 | 0,158530 | 25 → 26 |
| Sódio, categoria iogurte | 0,053654 | 0,053620 | 136 → 137 |

As médias estão em g/100 g. Elas diminuíram porque cada medida incluída está abaixo da média anterior de seu recorte. As estatísticas dos outros nutrientes permanecem iguais. Os dois bancos passaram no `PRAGMA integrity_check`. A cópia da v2.1 preservou os 298 IDs por código de barras.

## Arquivos e reprodução

O pacote local em `data/processed/curada_v2_1/` contém:

- `base_curada_v2_1.csv`, `.json` e `.xlsx`. A planilha inclui a aba **Correções**.
- `correcoes_v2_1.csv`, com código de barras, campo, valor original, valor validado, unidade, fonte, método, status e data da revisão.
- `comparacao_v2_0_v2_1.json`, com os campos alterados, preenchimento dos 90 campos, estatísticas gerais, por escopo e por categoria, além das pendências.
- `manifesto_v2_1.json`, com o SHA-256 do consolidado de origem e dos arquivos exportados.
- `biodessert_v2_1.db`, banco separado para validação da importação.

Reexecute a exportação e a importação de teste em um diretório novo:

```bash
python -m scripts.curar_base_v21 --saida data/processed/curada_v2_1_reproducao \
  --banco-origem data/biodessert.db
```

A opção `--banco-origem` abre o SQLite de referência em modo somente leitura, cria uma cópia e aplica a importação nessa cópia. Sem essa opção, o comando gera apenas os arquivos de exportação.
