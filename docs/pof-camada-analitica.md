# Indicadores analíticos locais da POF

A camada usa os sete conjuntos tratados da **POF 2024–2025, Primeiros Resultados**, na revisão local de **30/11/2026**. O recorte conservador reúne 20.130 registros, 74 códigos de produto e 13.013 unidades de consumo (UCs) com registro. O recorte incerto, com 636 registros, é consultado separadamente. Nenhuma tabela da camada original é modificada. [Manifesto dos originais](../recursos/pof/originais.json) · [Documentação oficial da POF](https://www.ibge.gov.br/estatisticas/sociais/populacao/48756-pof-pesquisa-de-orcamentos-familiares-2024-2025.html)

## API local

O prefixo é `/pof/analitica`. O Swagger descreve os contratos tipados. Os caminhos do modo público continuam limitados à tabela homologada e seus metadados.

| GET | Indicadores |
|---|---|
| `/resumo-economico` | Totais expandidos, valor médio e desembolso médio |
| `/categorias` | Categorias e participação no valor selecionado |
| `/produtos` | Códigos oficiais de oito dígitos e descrições |
| `/monetariedade` | Grupos monetário, não monetário e outra forma |
| `/ocorrencia` | Contagem e ocorrência ponderada, com `dimensao` opcional |
| `/geografia` | `dimensao=regiao`, `uf` ou `situacao` |
| `/perfil-socioeconomico` | Faixas de renda e composição amostral do domínio e das UCs com registro |
| `/contexto` | `dimensao=contexto`, `modulo` ou `forma` |
| `/qualidade` | Contagens de qualidade dos dois recortes separados e renda do domínio |
| `/precisao` | Situação da validação estatística |
| `/indicadores` | Catálogo de indicadores derivados e vínculos com as colunas originais |

`recorte=conservador` é o padrão e `recorte=incerto` seleciona a outra tabela. UF, região, situação e faixa de renda definem o domínio. Categoria, forma, módulo, código oficial de produto e contexto de alimentação selecionam as linhas dentro dele. A rota de qualidade aplica os mesmos filtros a cada recorte, devolvendo ambos em objetos separados. Um domínio sem UCs resulta em médias e proporções nulas. Um domínio existente sem linhas selecionadas tem ocorrência zero no total e nos agrupamentos que representam subdomínios existentes. Agrupamentos por características do registro listam apenas os grupos observados sob os filtros. Combinações válidas sem resultado mantêm HTTP 200. Filtros repetidos, desconhecidos ou inválidos retornam 422.

## Fórmulas e metadados

Considere `A` as linhas selecionadas, `D` as UCs do domínio e `U(A)` as UCs distintas com ao menos uma linha. A UC é deduplicada por `COD_UPA + NUM_DOM + NUM_UC`. O peso final do domicílio é aplicado a cada UC. Nas dimensões de UF, região, situação e faixa de renda, o denominador é recalculado para cada subdomínio.

| Indicador | Cálculo | Unidade |
|---|---|---|
| Registros e UCs distintas com registro | Número de linhas em A e de UCs em U(A), respectivamente | Registros e UCs amostrais |
| UCs amostrais do domínio | Número de UCs em D, incluindo as sem registro | UCs amostrais |
| UCs ponderadas do domínio e com registro | Soma de `PESO_FINAL` sobre D e U(A), respectivamente | UCs ponderadas |
| Proporção ponderada de UCs com registro | Soma dos pesos de U(A) ÷ soma dos pesos de D | Fração de 0 a 1 |
| Valor total mensal expandido | Soma sobre A de `V8000_DEFLA × FATOR_ANUALIZACAO ÷ 12 × PESO_FINAL`, com V8000_DEFLA convertido de centavos para real no SQLite | R$/mês |
| Valor monetário, não monetário e outras formas | Mesma soma por `V9002`, códigos 1–6, 7–11 e 12, respectivamente | R$/mês |
| Valor médio mensal de aquisição por UC | Valor total mensal expandido ÷ soma dos pesos de D | R$/UC/mês |
| Desembolso médio mensal por UC | Valor monetário mensal expandido ÷ soma dos pesos de D | R$/UC/mês |
| Participação da categoria | Valor da categoria ÷ valor total do mesmo recorte, com os mesmos filtros exceto categoria | Fração de 0 a 1 |
| Média amostral de moradores | Total de moradores vinculados ÷ UCs com vínculo no grupo | Moradores/UC |
| Proporção amostral de UCs com menores | UCs com pelo menos um menor de 18 anos e idades completas ÷ UCs com idades completas | Fração de 0 a 1 |

O cálculo usa `aquisicoes` ou `classificacao_incerta`, `produtos`, `formas_aquisicao`, `domicilios`, `unidades_consumo` e, na composição, `moradores`. O catálogo derivado detalha fonte, nomes técnicos, finalidade, filtros, denominadores e limites. As definições não aumentam o total de 255 pares tabela–campo originais do dicionário.

Os valores são mensalizados, mas a ocorrência é a observação durante os instrumentos de coleta. Uma UC pode aparecer em vários grupos, e a soma das UCs dos grupos pode ultrapassar o total deduplicado. Valor de aquisição inclui formas não monetárias quando selecionadas. As medidas não permitem estimar preço por unidade física, faturamento, participação de mercado, frequência individual, preferência ou alcance comercial anual.

### Qualidade e renda

No conservador, há 19.501 valores correntes informados, 363 ausentes, 266 ignorados, 252 linhas com marca de imputação e 20.130 valores deflacionados preenchidos. No incerto, as mesmas contagens são 615, 11, 10, 11 e 636. Ausência, valor ignorado, imputação e presença de valor deflacionado são estados distintos e podem se sobrepor conforme o campo.

Os contadores por campo distinguem nulo, texto vazio e valor preenchido. A aplicabilidade do informante segue a despesa individual. Último mês e número de meses são inaplicáveis nos quadros do recorte. Campos sem condição de aplicabilidade identificável recebem nulo nessa medida. O subgrupo oficial é contado sobre linhas de aquisição vinculadas ao produto, de modo que um mesmo subgrupo vazio pode contribuir várias vezes.

As quatro UCs com renda menor ou igual a zero têm **RENDA_TOTAL igual a zero**, confirmado nas linhas correspondentes do `MORADOR.txt`. Nenhuma delas tem registro nos dois recortes. Os zeros ficam na primeira faixa de renda pela regra vigente, continuam no denominador dos domínios correspondentes e aparecem separados de nulos e negativos na qualidade. O dicionário oficial define RENDA_TOTAL como rendimento bruto total mensal da UC, com componentes monetários, não monetários e variação patrimonial. O valor registrado não permite atribuir uma causa individual ou classificar a condição econômica dessas UCs.

### Precisão

O dicionário oficial identifica `REP_POF_1` a `REP_POF_200` como pesos bootstrap para variância. A leitura de `PESOS_REPLICACAO.txt` confirmou 77.231 chaves domiciliares únicas, correspondência completa com os domicílios tratados, 200 valores por domicílio e ausência de pesos negativos ou vazios. Pesos de réplica iguais a zero existem e foram preservados. A memória de cálculo de alimentação em R/SAS confirma o cálculo pontual, com valor deflacionado, anualização e peso final. O material verificado não permitiu reproduzir o fator de escala, a centralização e o tratamento oficial de domínios para variância. [Microdados e memória de cálculo oficiais](https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/)

As estimativas permanecem **pontuais, com precisão não determinada**. Erro-padrão, CV, intervalo e classificação são nulos. As contagens de suporte amostral ficam visíveis, inclusive em células pequenas, sem rotulá-las com faixas de precisão inventadas. A validação inferencial depende da especificação oficial, do tratamento dos denominadores de réplica e da reprodução de pelo menos uma medida oficial comparável.

### Leitura para a Frente C

Use valor mensal por UC e participação no recorte para comparar categorias. Região, UF, renda e situação ajudam a identificar onde investigar diferenças, com precisão ainda indeterminada. Contexto, instrumento e forma ajudam a orientar perguntas de pesquisa sobre acesso e modalidades de aquisição. A composição amostral mostra vínculos domiciliares e usa denominadores próprios de cobertura de idades e moradores. Ela não identifica quem adquiriu ou ingeriu o item. Uma oportunidade de desenvolvimento identificada por esses indicadores é uma hipótese a testar em pesquisa própria, sem ligação individual com Freire.

Exemplo abreviado de `GET /pof/analitica/resumo-economico` no modo local:

```json
{
  "recorte": "conservador",
  "dimensao": "total",
  "dados": [
    {
      "grupo": "total",
      "registros_amostrais": 20130,
      "ucs_distintas_com_registro": 13013,
      "ucs_amostrais_dominio": 77292,
      "proporcao_ponderada_ucs_com_registro": 0.19245046,
      "valor_medio_mensal_aquisicao_por_uc_rs": 13.90,
      "desembolso_medio_mensal_por_uc_rs": 13.71
    }
  ]
}
```
