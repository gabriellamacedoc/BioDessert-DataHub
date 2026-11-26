# Dicionário de dados da base v2

O CSV consolidado tem 90 campos. O SQLite e a API acrescentam `id`, um inteiro interno preservado nas atualizações. O código de barras é a chave de negócio textual e preserva zeros à esquerda. Campos ausentes são representados por `NULL` no banco e `null` no JSON. Termos e tags são armazenados como texto separado por vírgulas, salvo indicação em contrário.

## Identificação, apresentação e mercado

| Campo | Tipo | Descrição |
|---|---|---|
| `codigo_barras` | Texto | Identificador único do produto na Open Food Facts. |
| `nome` | Texto | Nome do produto informado na fonte. |
| `nome_generico` | Texto | Nome genérico informado na fonte. |
| `marca` | Texto | Marcas registradas na fonte. |
| `categoria` | Texto | Categorias declaradas na fonte. |
| `categorias_coleta` | Texto | Categorias consultadas em que o produto apareceu. |
| `quantidade` | Texto | Conteúdo líquido declarado, com unidade quando informada. |
| `tamanho_porcao` | Texto | Porção declarada, com unidade quando informada. |
| `embalagem` | Texto | Descrição livre da embalagem. |
| `tipos_embalagem` | Texto | Tags de embalagem da fonte. |
| `paises` | Texto | Países associados ao registro na fonte. |
| `lojas` | Texto | Lojas informadas na fonte. |
| `locais_venda` | Texto | Locais de compra informados na fonte. |
| `marca_padronizada` | Texto | Campo de marca normalizado quanto a acentos e caixa. |
| `categoria_padronizada` | Texto | Rótulo intermediário derivado das tags de categoria. |
| `categorias_tags` | Texto | Tags de categoria originais. |
| `categoria_final` | Texto | Classe atribuída pelas regras de consolidação. |
| `relevancia_pesquisa` | Texto | Escopo principal, complementar, fora do escopo ou revisão manual. |
| `evidencia_classificacao` | Texto | Motivo textual da classe atribuída. |

## Ingredientes, características e rótulo

| Campo | Tipo | Descrição |
|---|---|---|
| `sabores_declarados` | Texto | Campo de sabores fornecido pela Open Food Facts. |
| `sabores_identificados` | Texto | Termos de sabor identificados no nome e nos sabores declarados durante o tratamento. |
| `sabores_padronizados` | Texto | Rótulos de sabor do vocabulário da etapa de enriquecimento. |
| `ingredientes_associados_a_sabores` | Texto | Termos de sabor identificados na lista de ingredientes. |
| `textura_mencionada` | Texto | Termos de textura identificados no nome do produto. |
| `ingredientes` | Texto | Lista de ingredientes, com prioridade para o texto em português quando disponível. |
| `ingredientes_estruturados` | Texto (JSON) | Estrutura de ingredientes serializada a partir da fonte. |
| `ingredientes_tags` | Texto | Identificadores de ingredientes da taxonomia da fonte. |
| `aditivos` | Texto | Tags de aditivos da fonte. |
| `origem_ingredientes` | Texto | Origem dos ingredientes informada pela fonte. |
| `classificacao_ingredientes` | Texto | Tags de análise de ingredientes da fonte. |
| `probioticos_mencionados` | Texto | Termos relacionados a probióticos encontrados no texto analisado no tratamento. |
| `culturas_bacterianas` | Texto | Menções a fermentos ou culturas encontradas no tratamento. |
| `prebioticos_mencionados` | Texto | Termos relacionados a prebióticos encontrados no tratamento. |
| `fibras_mencionadas` | Texto | Termos de fibras ou ingredientes associados encontrados nos ingredientes. |
| `adocantes_mencionados` | Texto | Termos de adoçantes encontrados no tratamento. |
| `fontes_proteicas` | Texto | Termos de fontes de proteínas encontrados nos ingredientes. |
| `alergenicos` | Texto | Alergênicos informados no campo de origem. |
| `tracos_alergenicos` | Texto | Menções a traços informadas no campo de origem. |
| `alergenicos_tags` | Texto | Tags de alergênicos da Open Food Facts. |
| `sem_lactose` | Texto | Status de identificação de menção relacionada à ausência de lactose. |
| `sem_adicao_acucar` | Texto | Status de identificação de menção de ausência de adição de açúcar. |
| `zero_acucar` | Texto | Status de identificação de menção de zero açúcar. |
| `alto_teor_proteico` | Texto | Status de identificação de menção de alto teor proteico. |
| `organico` | Texto | Status de identificação de menção de produto orgânico. |
| `sem_gluten` | Texto | Status de identificação de menção relacionada à ausência de glúten. |
| `alegacao_probiotica` | Texto | Status de identificação de alegação probiótica no texto de rótulo analisado. |
| `ingredientes_acucarados_e_derivados` | Texto | Ingredientes açucarados e derivados identificados no enriquecimento. |
| `tipos_adocantes` | Texto | Rótulos padronizados de adoçantes identificados nos ingredientes. |
| `microrganismos_identificados` | Texto | Menções padronizadas a microrganismos identificadas na etapa de enriquecimento. |
| `ingredientes_potencial_prebiotico` | Texto | Termos de ingredientes com potencial prebiótico identificados nos ingredientes. |
| `selos` | Texto | Selos ou rotulagem informados na fonte. |
| `selos_tags` | Texto | Tags de selos e rotulagem da fonte. |
| `nutriscore` | Texto | Classe Nutri-Score presente na fonte. |
| `nova_group` | Texto | Grupo NOVA informado pela fonte. |

## Nutrição e validação

| Campo | Tipo e unidade | Descrição |
|---|---|---|
| `energia_kcal_100g` | Real, kcal/100 g | Energia. |
| `proteinas_100g` | Real, g/100 g | Proteínas totais. |
| `acucares_100g` | Real, g/100 g | Açúcares totais. |
| `carboidratos_100g` | Real, g/100 g | Carboidratos totais. |
| `gorduras_100g` | Real, g/100 g | Gorduras totais. |
| `gorduras_saturadas_100g` | Real, g/100 g | Gorduras saturadas. |
| `fibras_100g` | Real, g/100 g | Fibra alimentar. |
| `calcio_100g` | Real, g/100 g | Cálcio para análise após triagem. |
| `sodio_100g` | Real, g/100 g | Sódio para análise após triagem. |
| `sal_100g` | Real, g/100 g | Sal. |
| `ferro_100g` | Real, g/100 g | Ferro. |
| `potassio_100g` | Real, g/100 g | Potássio. |
| `magnesio_100g` | Real, g/100 g | Magnésio. |
| `vitamina_d_100g` | Real, g/100 g | Vitamina D. |
| `vitamina_b12_100g` | Real, g/100 g | Vitamina B12. |
| `acucares_adicionados_100g` | Real, g/100 g | Açúcares adicionados quando informados e aprovados na triagem. |
| `calcio_100g_original` | Real, valor da fonte | Cálcio antes da triagem, com unidade a verificar nos valores sinalizados. |
| `sodio_100g_original` | Real, valor da fonte | Sódio antes da triagem, com unidade a verificar nos valores sinalizados. |
| `acucares_adicionados_100g_original` | Real, valor da fonte | Açúcares adicionados antes da triagem. |
| `alerta_acucares_adicionados` | Booleano | Verdadeiro quando a triagem de açúcares adicionados sinaliza o valor. |
| `status_validacao_nutricional` | Texto | Status da triagem de cálcio e sódio. |
| `observacao_nutricional` | Texto | Campos e valores de cálcio ou sódio sinalizados para revisão. |
| `completude` | Real, % | Percentual de nove campos essenciais preenchidos. |
| `qualidade_registro` | Texto | Faixa de qualidade por completude: Alta, Média ou Baixa. |

## Proveniência

| Campo | Tipo | Descrição |
|---|---|---|
| `imagem_produto` | Texto (URL) | Endereço da imagem frontal do produto. |
| `imagem_rotulo_nutricional` | Texto (URL) | Endereço da imagem do rótulo nutricional. |
| `imagem_ingredientes` | Texto (URL) | Endereço da imagem da lista de ingredientes. |
| `idioma` | Texto | Código de idioma fornecido pela fonte. |
| `ultima_atualizacao` | Texto (ISO 8601) | Data e hora da última atualização informada pela fonte. |
| `data_extracao` | Texto (ISO 8601) | Data e hora da extração do snapshot. |
| `url_produto` | Texto (URL) | Página de origem do produto. |
| `fonte` | Texto | Nome da fonte do registro. |
| `licenca_base` | Texto | Licença da base de origem. |
| `metodo_enriquecimento` | Texto | Método usado para derivar os campos de enriquecimento. |
| `tipo_fonte` | Texto | Classificação da natureza da fonte. |
| `versao_base` | Texto | Versão da consolidação. |
