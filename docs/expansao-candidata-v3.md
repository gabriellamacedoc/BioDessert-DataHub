# Etapa 35 · Candidata v3.0

A candidata é um pacote separado e permanece inativa. A API 2.2.0 e o dashboard continuam usando a v2.1. O banco científico de Freire et al. permanece com 84 registros e checksum idêntico.

## Coleta e resultado

A coleta anterior registrou 22 consultas e três falhas. Sobremesas lácteas, cremes de sobremesa e páginas de produtos fermentados tiveram falhas nessa rodada. O plano novo priorizou categorias específicas e rótulos. A Open Food Facts v2 usa filtros taxonômicos por país, categoria e rótulo. As expressões em português, inglês e espanhol são aplicadas aos campos retornados para registrar temas e, nos novos produtos, completar sabores identificados no nome ou no campo de sabores. Elas não simulam busca textual no servidor nem convertem menções em comprovação de benefícios.

| Filtro tentado, sempre com `en:brazil` | Resultado |
|---|---|
| Iogurtes probióticos | 200, zero resultados |
| Iogurtes gregos | 503, depois 200 com 20 resultados e zero novos códigos aproveitados |
| Pudins lácteos | 200, zero resultados |
| Cremes de sobremesa | 503, depois 200 sem resultados |
| Leites fermentados | 200, zero resultados |
| Kefir | 503, coleta interrompida |

O checkpoint cumulativo registrou oito requisições, quatro vazias, uma com resultados e três falhas HTTP 503. A sondagem anterior ao primeiro checkpoint também recebeu 503 e é contabilizada separadamente. As demais consultas do plano ficaram pendentes. Nenhum produto novo foi incorporado, e a meta condicional de 500 não foi atingida. Uma página sem resultados indica ausência de resultados para aquele filtro, sujeita à cobertura e à taxonomia da fonte.

A documentação oficial descreve um limite de 10 consultas de busca por minuto e recomenda o uso de exportações em volumes maiores. O coletor espaça o início das requisições em pelo menos sete segundos, aplica limite por execução, interrompe em 429 ou 503, respeita `Retry-After` quando disponível e mantém os checkpoints anteriores. Execute apenas um coletor por vez. [Documentação oficial](https://openfoodfacts.github.io/documentation/docs/Product-Opener/api/)

## Reprodução

```bash
python -m scripts.coletar_v3 --retomar CAMINHO_DO_PROGRESSO_JSON
python -m scripts.montar_candidata_v3 --snapshot CAMINHO_DO_SNAPSHOT_JSON --saida DIRETORIO_NOVO
```

O caminho do checkpoint é exibido na inicialização. A retomada pula consultas concluídas e cria um novo diretório versionado. O snapshot registra origem, consultas, falhas e SHA-256. A montagem reutiliza o pipeline de 90 campos para tratar o bruto e parte do SQLite curado para preservar IDs. Registros novos precisam de nome, completude mínima de 50% e classificação no escopo principal ou complementar. Eventuais rejeições são registradas na triagem, com os dados brutos preservados no snapshot. Os 298 registros de referência são mantidos a partir da versão curada, incluindo as duas correções nutricionais.

## Qualidade e cobertura

A candidata reproduz a distribuição da v2.1. Há 269 registros no escopo principal, 5 no complementar, 23 fora do escopo e 1 em revisão manual. A completude média é 87,0623% e há 85 marcas padronizadas distintas, seis inconsistências nutricionais pendentes e zero códigos duplicados. O relatório JSON contém as distribuições completas e ausências por nutriente.

No escopo principal continuam 46 identificações de morango, cinco de frutas vermelhas e zero de pistache. Há nove produtos com microrganismos identificados, três com ingredientes de potencial prebiótico, dez com menção de ausência de adição de açúcar, três com cremosidade mencionada e dez sobremesas lácteas. Entre elas, nenhuma tem menção probiótica, microrganismo identificado ou ingrediente de potencial prebiótico segundo os campos analisados. Uma menção de ausência de adição de açúcar não é a mesma coisa que uma alegação de redução de açúcar. A ausência de informação no campo também não determina a composição do produto.

A recomendação é manter a v2.1 ativa, pois a rodada não ampliou a cobertura. Em outra rodada, retome o checkpoint ou prepare uma estratégia sobre a exportação oficial, aplicando os mesmos filtros e critérios de qualidade antes de solicitar a ativação.
