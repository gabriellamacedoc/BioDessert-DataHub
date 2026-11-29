# Revisão 6.1

## Diagnóstico da etapa 6

A inspeção no Chrome mostrou que a separação em páginas resolveu a extensão do dashboard estável, mas o menu de 11 destinos com o mesmo peso e as tabelas logo no início ainda exigiam familiaridade com o projeto.

| Seção | Obstáculo observado |
|---|---|
| Visão geral | A tabela inicial reúne números de naturezas diferentes e prioriza inventário sobre tarefas. |
| Catálogo | Campos básicos e avançados têm o mesmo peso. Falta uma busca evidente. |
| Nutrição | A tabela inteira vem antes do gráfico. Cobertura e ausência exigem interpretação. |
| Pesquisas | Fichas fechadas exibem quase só os títulos; o explorador de resultados também está na página. |
| Consumo | A tabela NHANES vem antes da apresentação das duas fontes. |
| Mercado | Oferta, preço normalizado, captura e validação disputam espaço na mesma linha. |
| Avaliações | O método compete com o significado das medidas. Falta uma leitura guiada por categoria. |
| Oportunidades | Uma ficha com campos repetidamente vazios domina a página. |
| Fontes | Muitas tabelas pequenas com a mesma estrutura dificultam a varredura. |
| Qualidade | As tabelas de alertas e cobertura aparecem sem uma escolha de tarefa. |
| Histórico | Tabelas de versões enfatizam identificadores e têm pouca noção de sequência. |

## Arquitetura e regras

Início, Produtos, Pesquisas, Mercado, Oportunidades e Sobre os dados. Os endereços da etapa 6 continuam válidos. Os resultados científicos consolidados ficam também em `#pesquisas/explorar`. O Índice de estudos permite busca bibliográfica, e a ficha usa três níveis de informação. A seleção de resultados de destaque exige uma medida comparável no mesmo estudo, etapa, unidade, estatística e escala; quando esse contexto não está demonstrado, a interface apresenta o caminho para explorar os dados sem ranquear resultados por magnitude. Freire usa seleção temática e preserva localizadores e estados de revisão.

A paleta combina verde profundo, verde suave, fundo marfim discreto e âmbar para alertas. A tipografia do sistema e os espaços consistentes evitam dependências externas. Linhas divisórias são reservadas para tabelas e agrupamentos. Fichas secundárias aparecem sob demanda. Os dados autorizados, os critérios de cálculo, os estados de curadoria e os links originais continuam na interface.

## Execução

Os componentes estáveis rodam em 8000 e a prévia da etapa 6 em 8001. Na cópia isolada 6.1, siga o comando de inicialização do [guia anterior](interface-pesquisa.md), trocando a porta para 8002. O mesmo catálogo, manifesto e evidências são lidos em modo somente leitura.

## Comparação das três interfaces

| Versão | Organização e carga visual | Rastreabilidade e exploração |
|---|---|---|
| Estável, 8000 | Uma página extensa com gráficos, tabela de produtos, Freire e distribuição subsequentes. | Mantém os filtros e as listas estáveis. Para mudar de área, é preciso percorrer a página. |
| Etapa 6, 8001 | Onze destinos independentes; textos, filtros e dados detalhados frequentemente aparecem juntos. | Fontes navegáveis, fichas, dicionário e filtros. A lista de publicações e a exploração científica compartilham a página. |
| Etapa 6.1, 8002 | Seis grupos, página inicial com quatro medidas e menus ou abas com revelação sob demanda. | Biblioteca pesquisável, exploração consolidada própria, ficha por etapas, fontes junto ao contexto. Preserva as bases e rotas das versões anteriores. |

## Percursos de referência

As contagens a seguir indicam o caminho curto a partir do Início, considerando uma ativação por link, submenu, botão ou envio de busca. Digitação e rolagem ficam fora da contagem. Há verificações automatizadas de componentes desses percursos, com navegação por endereço usada para conferir páginas independentes; as contagens não são medições com usuários.

| Tarefa | Caminho | Ativações sem menu móvel |
|---|---|---:|
| Entender o projeto | Início | 0 |
| Encontrar produto | Explorar produtos → enviar busca | 2 |
| Ver composição de um produto | Explorar produtos → abrir produto → Composição nutricional | 3 |
| Encontrar publicação | Consultar pesquisas científicas → enviar busca | 2 |
| Entender metodologia | Consultar pesquisas científicas → abrir publicação | 2 |
| Consultar resultados da publicação | Consultar pesquisas científicas → abrir publicação → Dados extraídos | 3 |
| Rastrear gráfico nutricional | Produtos → Composição nutricional → fonte do gráfico | 3 |
| Distinguir Brasil e EUA | Agregados de consumo | 1 |
| Consultar oferta | Ofertas comerciais | 1 |
| Entender avaliações | Mercado → Avaliações de consumidores | 2 |
| Identificar limites de um estudo | Consultar pesquisas científicas → abrir publicação → Limitações e referências | 3 |
| Encontrar as bases ativas | Sobre os dados → Versões e histórico | 2 |

O Chrome cobriu 11 seções em três larguras, links e estados ativos, submenus, paginação, filtros, diferentes fichas, valores das áreas e o isolamento de manifesto simulado. A verificação de teclado cobriu o foco do link de salto e a ativação do menu pela barra de espaço. Foram avaliados cinco pares de cores, com razões de contraste entre 6,12:1 e 13,30:1. A inspeção visual e heurística não substitui uma sessão de usabilidade com pesquisadoras e pesquisadores, nem constitui certificação de acessibilidade.

O código da API, a camada de dados e o dicionário autorizado permaneceram idênticos à etapa 6. A mudança de produção proposta é limitada a painel.css, plataforma.js e este documento; scripts, capturas, perfis temporários e logs são evidências locais. O backup permanente da etapa 6 exclui somente o perfil transitório do Chrome, que não contém código, resultados nem as capturas entregues. A identificação institucional fica preservada.
