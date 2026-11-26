# Freire et al. (2026) · Evidências agregadas conferidas no PDF

[DOI 10.1016/j.foodres.2025.117874](https://doi.org/10.1016/j.foodres.2025.117874)

A etapa 34 confere os resultados no artigo integral, Food Research International 223, 117874, e substitui o cadastro provisório. A API 2.2.0 lê `data/evidencias_cientificas.db`, separado do catálogo v2.1. Use `python -m scripts.integrar_freire_2026` para reproduzir o banco e as exportações locais CSV, JSON e XLSX, com manifesto SHA-256 em `data/processed/evidencias/freire_2026/`. O PDF permanece fora do versionamento e dos pacotes gerados.

## Proveniência e precisão

- **Conferido no PDF** identifica valores publicados ou sínteses em redação própria. Os dez sabores da Tabela 2 foram conferidos sem alteração. O texto da seção 3.3 declara 75 menções a probióticos, 49 a compostos bioativos e 25 a vitaminas e minerais.
- **Aproximado** identifica leituras das barras da Figura 4 por interpolação na escala linear, arredondadas à unidade. A margem de ±2 é uma indicação de leitura e não um intervalo estatístico. Para saúde intestinal, o próprio texto diz quase 90 menções, sem margem informada.
- **Conflitante** marca versões divergentes que foram preservadas. Quando a fonte é uma figura sem rótulos numéricos, o valor fica exclusivamente no campo `frequencia_aproximada`.
- **Indisponível** indica categorias ou condições mencionadas sem dados numéricos verificáveis no material recebido. Nenhuma porcentagem foi calculada com denominador presumido.

A amostra analítica foi de 177 em 196 respostas iniciais. A diferença corresponde a 19 exclusões. A coleta online por bola de neve ocorreu de outubro de 2024 a janeiro de 2025. O questionário teve 12 perguntas e o estudo usou IRaMuTeQ e análise de correspondência. A seção 3.2 informa 140 palavras distintas e 870 ocorrências. As oito classes representam parcelas do corpus textual. Recuperam temas lexicais, não tamanhos de grupos de participantes.

### Divergências e limites

- Cada dimensão demográfica do texto soma 176 frequências, ante 177 respostas válidas. As somas percentuais publicadas são 100,0% para gênero, 99,9% para estado civil, 100,3% para idade, 99,7% para região e 99,8% para escolaridade.
- A escolaridade do texto da p. 9 e as barras da Figura 6E, p. 10, divergem. Por exemplo, graduação completa consta como 49 no texto e aparece próxima de 27 no gráfico, enquanto graduação incompleta consta como 25 no texto e aparece próxima de 52 no gráfico. As duas versões ficam identificadas na demografia.
- Na ordem mais de três vezes por semana, até três vezes por semana e ocasionalmente, a p. 2 informa **107, 38, 32** e a p. 9 informa **31, 38, 107** (17,4%, 21,3% e 60,1%). As contagens somam respectivamente 177 e 176, e os percentuais da p. 9 somam 98,8%. A Figura 6F acompanha o padrão da p. 9. A divergência requer esclarecimento dos autores antes de qualquer conclusão sobre frequência de consumo.
- O estudo tem predominância feminina (137, 77,8% publicados) e do Sudeste (133, 75,4% publicados). O recrutamento não probabilístico e a concentração da amostra limitam a generalização nacional.
- A seção *Data availability* (p. 11) informa disponibilização mediante solicitação. O artigo cita os apêndices A, B e C nas pp. 2, 4 e 11. Os arquivos suplementares e microdados individuais não acompanham o PDF recebido, e a licença de reutilização dos microdados não foi confirmada.

## Comparação com os produtos do escopo principal

No catálogo v2.1, 161 de 269 produtos têm sabor identificado. Os 108 restantes têm o campo ausente. A correspondência usa o nome normalizado do sabor e compara menções da amostra com produtos cadastrados, em unidades separadas.

| Tema | Evidência | Hipótese exploratória |
|---|---|---|
| Frutas vermelhas | 42 menções no estudo, 5 produtos identificados | Avaliar protótipos e aceitação sensorial. |
| Morango | 50 menções, 46 produtos identificados | Usar como sabor de referência em testes comparativos. |
| Pistache | 5 menções, 0 produtos identificados | Investigar como alternativa de nicho, considerando o custo e a cobertura incompleta do catálogo. |
| Probióticos e prebióticos | 75 e aproximadamente 16 menções. Há 9 produtos com microrganismos identificados e 3 com ingredientes com potencial prebiótico | Avaliar formulações e comunicação respaldada por evidência apropriada. Menção a microrganismo não demonstra alegação probiótica ou benefício clínico. |
| Redução de açúcar | A classe 7 aborda açúcar e dietas específicas. O catálogo tem 194 produtos com dados de açúcares totais e 176 com dados de adicionados | Testar redução de açúcar junto de aceitação sensorial e da qualidade da textura. |
| Textura e cremosidade | As classes 2, 3, 6 e 7 apontam aspectos sensoriais. O catálogo tem 8 registros com textura mencionada e 3 com menção a cremosidade | Medir textura em testes dedicados, dado o baixo preenchimento nos rótulos. |
| Praticidade e acessibilidade | A classe 8 destaca conveniência. Preço é a principal barreira descrita na seção 3.3 | Comparar embalagens, porções e preços em nova avaliação científica. |

Zero registros identificados não comprova ausência da característica no produto. A comparação não mede participação de mercado, demanda comercial, efeito terapêutico ou correlação individual.

## API e dashboard

As rotas `/evidencias/estudos`, `/evidencias/estudos/{id}`, `/evidencias/resumo` e as nove rotas por seção oferecem as evidências e sua proveniência. `/fontes` informa a disponibilidade mediante solicitação. `/analises/comparacao-sabores` e `/analises/comparacao-ingredientes` cruzam resultados agregados do artigo com o catálogo. O dashboard apresenta gráficos demográficos, de sabores, ingredientes, motivações, barreiras e classes, com as duas versões conflitantes de escolaridade e hábitos separadas por origem.
