# Metodologia da POF e disponibilização

O BioDessert-DataHub usa duas fontes de dados na Frente C. A POF 2024–2025 do IBGE descreve aquisição e despesa. Freire et al. reúne resultados científicos agregados para consulta independente. O estudo e a POF têm populações, instrumentos e unidades diferentes. [Microdados e memória de cálculo do IBGE](https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/) · [Publicação de Freire](https://doi.org/10.1016/j.foodres.2025.117874)

## Recortes e variáveis

O recorte conservador da revisão de 30/11/2026 reúne 20.130 linhas da caderneta coletiva e da despesa individual, com 74 códigos de item e 13.013 unidades de consumo (UCs). Pudins e sobremesas de base não confirmada somam 636 linhas em tabela separada. As categorias derivam do cadastro de produtos e do tradutor de alimentação. Menções de rótulo e categorias do cadastro não sustentam inferência de funcionalidade ou efeito probiótico.

O SQLite local guarda chaves oficiais, produto, forma de aquisição, valores corrente e deflacionado, marca de imputação, fatores oficiais, UF, estrato, situação urbana ou rural, renda bruta da UC e composição dos moradores. O dicionário local registra origem, tipo, unidade e completude dos 67 campos. A ligação com a UC descreve composição e renda domiciliar. Ela não identifica o consumidor de cada item. Os arquivos publicados nesta revisão não fornecem quantidade física, estabelecimento ou microdados de ingestão pessoal.

## Indicadores e pesos

As contagens de linhas e de UCs com ocorrências são amostrais. A despesa observada por linha usa o valor informado em reais quando presente. A estimativa mensal expandida usa valor deflacionado multiplicado pelo fator anual e pelo peso final da UC, dividido por 12. A média mensal ponderada divide esse total pela soma de pesos de todas as UCs do domínio, incluindo as UCs sem ocorrência selecionada.

Os códigos 1 a 6 representam formas monetárias. Os códigos 7 a 11 representam formas não monetárias, como doação, troca e produção própria. O código 12 é “Outra” e fica sem classificação monetária. As estimativas sem filtro incluem valores monetários e não monetários. Valor de produção própria ou doação não representa desembolso. As estimativas são pontuais do recorte analítico e não incluem intervalos de confiança.

## Tabela nacional do modo público

A instância pública lê um único arquivo agregado, separado do SQLite. São divulgados dois indicadores por categoria, para o domínio Brasil e todas as formas de aquisição. As contagens são arredondadas para múltiplos de dez e as médias mensais ponderadas por UC para múltiplos de R$ 0,10. A regra editorial do projeto exige pelo menos 100 domicílios amostrais por categoria e contribuição máxima de 10% de um mesmo domicílio em cada medida antes do arredondamento.

O recorte público não aceita filtros ou cruzamentos. Não oferece totais suplementares, microdados, códigos de item ou perfis de pequena área. As seis categorias desta revisão passaram pelos dois testes de divulgação. A partir das rotas públicas não há combinação de recortes sobrepostos que isole um domicílio. A avaliação se refere à tabela divulgada nesta revisão e não constitui garantia de anonimato diante de outras divulgações ou dados externos. Uma nova revisão deve ser avaliada em conjunto com o que já estiver público.

Os originais, o SQLite detalhado, os CSVs e o backup ficam locais. O FTP disponibiliza os originais para acesso público. A documentação consultada não explicita uma licença de redistribuição em bloco dos microdados ou da base derivada linha a linha. As instruções de execução separam os insumos locais do arquivo agregado usado no modo público. [Diretório oficial do IBGE](https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/)
