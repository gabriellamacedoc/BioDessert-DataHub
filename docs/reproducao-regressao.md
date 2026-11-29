# Regressão autocontida e histórica

Use Python 3.14 e as dependências de `requirements.txt`. Na raiz da cópia do código, crie um ambiente virtual e instale as dependências.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Modo autocontido

```sh
.venv/bin/python -B -m scripts.regressao autocontido
```

O executor usa um subprocesso em diretório temporário. Catálogo, evidências e distribuição usam somente exemplos fictícios e a distribuição temporária é identificada como demonstração sintética. O teste percorre os 25 caminhos históricos e os dois caminhos da consolidação e verifica dashboard, filtros, paginação, integridade, proveniência, erros de distribuição, restrições de esquema, estimativas e supressão da POF e regras do coletor simulado. A execução dispensa insumos particulares e não faz consultas externas.

## Modo histórico

```sh
.venv/bin/python -B -m scripts.regressao historico --insumos DIRETORIO_AUTORIZADO
```

A raiz autorizada deve manter os caminhos relativos abaixo. O executor copia apenas os insumos declarados para um ambiente temporário e executa os 64 casos de `tests/`, incluindo os dez das candidatas científicas. Relata aprovados, reprovados, pulados, erros de caso e erros de preparação. Uma execução incompleta retorna código diferente de zero. Os módulos privados em Python são executados pela suíte histórica. Use cópias autorizadas e confiáveis.

| Grupo | Insumos sob a raiz autorizada |
|---|---|
| Bancos de referência | `data/biodessert.db`, `data/evidencias_cientificas.db`, `data/processed/curada_v2_1/biodessert_v2_1.db` |
| Pipeline do catálogo | `data/raw/base_ampliada_v2.json` e os CSVs `base_consolidada_v2.csv`, `base_tratada_v2.csv`, `base_validada_v2.csv` e `base_enriquecida_v2.csv` sob `data/processed/` |
| Pacotes científicos | `data/processed/evidencias/v2_candidata/` e `data/processed/evidencias/v3_candidata/`, cada um com `manifesto.json` e todos os arquivos listados em `arquivos_sha256`, incluindo o SQLite correspondente |
| Entradas científicas v2 e v3 | `scripts/evidencias_v2/extracoes.py`, `scripts/evidencias_v2/mapa_pof.csv`, `scripts/evidencias_v3/extracoes.py` |
| Entradas científicas v4 | `scripts/evidencias_v4/estudos.py`, `scripts/evidencias_v4/mercado.py`, `scripts/evidencias_v4/ofertas.csv` |

Os 64 casos usam os pacotes científicos v2 e v3 já preservados. A suíte não precisa do ZIP bruto da POF, de PDFs, de capturas, do pacote v4 pronto ou da distribuição estável real. Os testes da consolidação montam uma distribuição temporária. A conferência dos 1.380 registros da distribuição real é uma verificação operacional separada.

## Organização das candidatas

As candidatas científicas v2, v3 e v4 são etapas da pesquisa. O catálogo comercial curado v2.1 tem sequência própria. Os cinco documentos históricos descrevem as etapas científicas, e os montadores `expandir_evidencias.py`, `continuar_evidencias.py` e `ampliar_evidencias_v4.py` preservam os fluxos originais. A montagem completa precisa das entradas autorizadas nos caminhos esperados. A montagem original da v3 também exige o ZIP oficial da POF indicado na documentação daquela etapa. Os testes não ativam nenhuma candidata. Os caminhos do serviço estável ficam fora do subprocesso de regressão.

O modo de demonstração do README serve para iniciar a aplicação com esquemas vazios. Ele tem finalidade distinta da regressão autocontida, que popula exemplos sintéticos, e da regressão histórica, que verifica os resultados reais de referência. Use os comandos de regressão acima para evitar que a descoberta direta de `tests/` dependa implicitamente do conteúdo local.
