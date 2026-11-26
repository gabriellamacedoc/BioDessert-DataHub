# Metodologia do BioDessert DataHub

## Catálogo de produtos

O snapshot v2 preserva 298 códigos de barras distintos da Open Food Facts. A coleta agregou consultas por categorias de interesse e deduplicou por código textual. O JSON bruto preserva a data, as consultas e falhas registradas na coleta. A base contém 269 produtos no escopo principal, 5 no complementar, 23 fora do escopo e 1 para revisão manual.

O fluxo reprodutível usa os scripts `tratar_base_v2`, `validar_base_v2`, `enriquecer_base_v2` e `consolidar_base_v2`. O tratamento extrai e organiza campos do catálogo. Valores nutricionais negativos nos campos tratados são descartados, e campos ausentes ficam nulos. A lista de campos essenciais para completude contém nome, marca, categoria, ingredientes, quantidade, energia, proteínas, açúcares totais e gorduras. A completude é a proporção preenchida desses nove campos, em percentual. A qualidade é Alta a partir de 80%, Média de 50% até menos de 80% e Baixa abaixo de 50%.

### Triagem nutricional

- Cálcio e sódio acima de 2 g/100 g são sinalizados para verificação de unidade. O valor analítico fica nulo e o original é preservado. Quatro valores foram sinalizados no snapshot.
- Açúcares adicionados abaixo de zero, acima de 100 g/100 g ou acima dos açúcares totais em mais de 0,5 g/100 g são sinalizados. A terceira regra exige um valor informado de açúcares totais. Quatro valores foram sinalizados no snapshot.
- Esses limites são regras de triagem do projeto. Os campos com sufixo `_original` ficam fora das médias e servem à auditoria. A unidade nutricional acompanha a base, com campos de massa em g/100 g e energia em kcal/100 g. A documentação da fonte define a normalização para a quantidade de referência. Consulte o rótulo para verificar a unidade e o produto em análises específicas. [Esquema nutricional da Open Food Facts](https://openfoodfacts.github.io/documentation/docs/Product-Opener/schemas/schemas/product_nutrition/)

### Enriquecimento e escopo

O enriquecimento faz correspondência de termos em campos como nome, ingredientes e informações de rótulo, de acordo com a regra de cada variável. Sabores declarados, sabores inferidos a partir do nome e ingredientes associados a sabores são preservados em campos distintos. A categoria padronizada deriva das tags de origem. A classificação final aplica regras adicionais para separar iogurte, iogurte grego, kefir, leite fermentado, sobremesa láctea e casos complementares, fora de escopo ou sujeitos à revisão. As evidências usadas ficam no registro. Essas regras ainda demandam revisão metodológica.

### Estatísticas e interpretação

- Cada média usa os valores analíticos disponíveis do próprio nutriente. A API fornece `validos` e `ausentes`, além de média, mediana, mínimo e máximo. Quando o recorte não contém valores utilizáveis, as medidas ficam nulas.
- A unidade de contagem das frequências é o produto. Um termo repetido em um produto conta uma vez. Um produto pode contribuir para vários termos do mesmo gráfico. As marcas são agrupadas pelo valor completo de `marca_padronizada`, que pode representar uma combinação de marcas informadas. Ingredientes usam `ingredientes_tags`. Alergênicos usam tags, com o campo textual como alternativa quando as tags estão ausentes.
- Menções a ingredientes, microrganismos e alegações são evidências textuais. Marcadores de menção não identificada e valores nulos são mantidos separadamente. A confirmação de funcionalidade probiótica exige evidência adicional.
- Frequências da Open Food Facts descrevem os produtos presentes no recorte, sujeito à cobertura da fonte, a rótulos incompletos, a diferenças de taxonomia e a falhas de coleta. Inferências sobre preferência, volume de vendas e participação de mercado exigem dados específicos.

## Futuras fontes de consumidores

O catálogo `/fontes` distingue fontes integradas de referências catalogadas. A integração de Freire et al. reúne em SQLite separado as evidências agregadas conferidas no PDF, com identificação das aproximações e divergências publicadas. O projeto não armazena respostas individuais. Consulte o [guia da integração](integracao-freire-2026.md). Uma futura pesquisa precisa de avaliação científica e deve manter armazenamento, importação e análises separados do catálogo de produtos. Priorize fontes diretamente relacionadas ao consumo de iogurtes e sobremesas lácteas funcionais, probióticos, prebióticos, preferências sensoriais, hábitos alimentares e motivações de consumo. A avaliação deve documentar população, amostragem, contexto, instrumento e licença.

## Estabilização da v2

A classificação final aceita as categorias intermediárias iogurte grego e leite fermentado como evidências de escopo principal. Pudim lácteo entra como sobremesa láctea no escopo principal. As regras explícitas de exclusão continuam com prioridade. A comparação de categoria final, relevância e evidência sobre os 298 registros encontrou zero alterações. O escopo ficou com 269 produtos principais, 5 complementares, 23 fora do escopo e 1 em revisão.

Os oito alertas foram reavaliados individualmente, mantendo o snapshot de referência. O [registro de revisão nutricional](revisao-nutricional-v2.md) documenta a unidade e a base de referência impressas nas fotos disponíveis, além dos casos sem evidência suficiente para substituição.

## Base curada v2.1

A curadoria usa a base consolidada v2.0 como referência imutável e registra cada alteração com evidência. Foram preenchidos apenas o cálcio do Yorgus Grego Coco e o sódio do Nestlé Morango 170 g. O valor da Flamboyant consta em mg/100 mL e segue pendente para o campo em g/100 g. O escore de completude mantém sua definição de nove campos essenciais, que não incluem cálcio nem sódio. Consulte a [nota da versão](base-curada-v2-1.md) para os resultados e o procedimento de reprodução.
