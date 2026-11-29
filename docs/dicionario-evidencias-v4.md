# Dicionário de dados da candidata científica v4

O esquema da v3 foi preservado. As tabelas abaixo acrescentam tipos de observação sem alterar a interpretação das linhas anteriores.

| Objeto | Unidade e finalidade |
|---|---|
| `ofertas_varejo` | Uma observação comercial de varejo por linha. A PK referencia `observacoes_comerciais`, que guarda preço, fonte, unidade, data e canal. A extensão guarda SKU, marca, categoria, sabor, sinal de disponibilidade online, alegação documentada e URL do produto. |
| `ofertas_varejo_detalhadas` | Visão com os campos comerciais e preços por 100 g ou 100 mL. Não converte volume em massa. A disponibilidade indica o estado na página e na data observada. |
| `indicadores_mercado` | Uma observação contextual por indicador, período e fonte. Tipo distingue estatística oficial, balanço e indicador setorial, estimativa comercial citada, monitoramento digital, prospectiva e material promocional. Valor e unidade são nulos para síntese qualitativa. |
| `auditoria_microfontes` | Uma avaliação por fonte de microdados. Registra repositório, condições, conteúdo observado e decisão editorial. O número importado conta linhas inseridas, não arquivos públicos encontrados. |
| `protocolo_hipoteses` | Uma proposta de verificação por hipótese. |
| `fundamentos_hipoteses` | Um fundamento favorável e um contraponto por hipótese nova, cada um com estudo ou fonte. O contraponto pode ser evidência divergente ou um limite de transferência. |

Os resultados científicos continuam em `resultados_agregados` e `achados_qualitativos`. Percepções declaradas de saúde, intenção de compra, lances experimentais, preços anunciados e observação de recompra têm granularidades distintas. A tabela POF continua com os mesmos registros da v3.
