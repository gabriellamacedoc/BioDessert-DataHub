# Expansão científica v3 candidata

O pacote é gerado com `python -m scripts.continuar_evidencias --pof data/raw/pof_2017_2018/Dados_20230713.zip`. A saída padrão é `data/processed/evidencias/v3_candidata`. Para reproduzir outra cópia use `--saida` com caminho novo. A base é cópia da candidata v2 verificada por manifesto, com preservação linha a linha. A candidata v2 está também em `backups-locais/cientifica-v2-20261126`. As bases ativas seguem sendo as referências anteriores.

## Fontes e qualidade

Pereira e Morais foram consultados em HTML de texto integral. Curti, os dois estudos de Ares e Siqueira foram consultados em PDF integral. Os dados acessíveis de Crown e Freire 2024 foram integrados como extração parcial. De Crown, foram extraídas também as linhas disponíveis das tabelas de familiaridade e concordância. A publicação de Freire informa que os dados de pesquisa não são compartilhados. A incerteza de licenciamento dos materiais integrais permanece registrada por fonte. Foram extraídos números explícitos e sínteses com origem; gráficos sem rótulo numérico, coordenadas de mapas e respostas não publicadas ficaram fora da carga.

As fases de questionário, equiparação da doçura e degustação de Crown têm tamanhos independentes. Curti tem amostras separadas por país. A lista livre e o teste CATA de Ares, Giménez e Bruzzone têm denominadores distintos. O termo gummy tem células repetidas da linha gelatinous na Tabela 2 do PDF, mas o total impresso é diferente; as células foram sinalizadas. Em Pereira os códigos de cor seguem as legendas, pois o texto chama L5 de azul. As contagens e percentuais de consumo concentrado foram preservados com status conflitante. Os resultados de Siqueira são agregados de cotações com unidade monetária por 100 g, sem disposição a pagar.

A revisão da v2 está em `revisao_conflitos_v2.csv`. Os valores e status anteriores foram preservados. Médias em pontos exigem escala, mas registros de preço, instrumental, frequência e p-valores têm unidades próprias. Percentuais sem número válido por questão, e percentuais de menções cujo denominador não foi explicitado, permanecem nulos no campo de denominador. O n da amostra está disponível separadamente.

## POF 2017–2018

O ZIP oficial tem 146.294.013 bytes e 16 arquivos TXT. A leitura usa as posições da edição de 13/07/2023. O arquivo original é preservado localmente, sem copiar respostas da POF para o SQLite científico. As saídas da POF na v3 são **estimativas agregadas**. A nova tabela `estimativas_pof` tem chave `(modulo,dominio,medida)` e campos de unidade, estimativa, erro padrão, CV, n elegível, n positivo, status e fonte de dados. As linhas suprimidas mantêm contagens de suporte sem divulgar o valor pontual.

O mapa mantém as descrições de cada cadastro e registra uma decisão por linha. O principal inclui descrições especificamente lácteas, e o complementar adiciona preparações plausíveis com descrição incompleta. Creme de leite, pós de preparo e mousse registrada como geleia ficam excluídos. Os itens de Despesa Individual, quadro 24, permanecem catalogados e separados da Caderneta Coletiva. Os códigos não identificam produtos funcionais.

No consumo, a chave de pessoa une o Morador ao Consumo Alimentar. As variáveis são V0403 (idade), V0404 (sexo), NIVEL_INSTRUCAO, RENDA_DISP_PC e UF. O dicionário também lista cor/raça e situação do domicílio, ainda sem estimativas nesta versão. O controle oficial usa a frequência ponderada do grupo Iogurtes no primeiro recordatório (quadro 72, 46.164 pessoas) da Tabela 2. A média exploratória em massa usa o primeiro recordatório por pessoa, assim como a Tabela 2 oficial, e inclui zeros de não consumidores. Essa média não reproduz a massa publicada e está identificada separadamente. A aquisição usa o valor deflacionado V8000_DEFLA agregado por domicílio no período da Caderneta Coletiva, incluindo domicílios sem registro para o recorte, sem anualização e sem confundir com consumo ou gasto fora do domicílio. Valores não monetários da caderneta podem estar incluídos no valor de aquisição.

Os dois módulos usam o PESO_FINAL do registro correspondente, estrato e UPA, com linearização de Taylor de razões por conglomerado e aproximação com reposição. A análise própria aplica n positivo mínimo de 30 e CV máximo de 30%, critérios de divulgação do projeto. As faixas de renda são descritivas em reais da edição, independentes dos quartos publicados. Nordeste e Pernambuco são domínios próprios. Nenhum cruzamento fino de idade por sexo por UF foi publicado.

## Dataverse

O depósito de Kowalska e Sołtysiak, DOI 10.58116/UEK/PUBLZH v1, oferece publicamente ODS e README TXT. O artigo associado DOI 10.32383/appdr/196513 informa 1.002 entrevistados. O número de linhas e pessoas distintas do ODS, valores ausentes, duplicidades, variáveis e dicionário do arquivo não puderam ser auditados porque os downloads binários não responderam. O artigo associado descreve frequência, critérios de escolha e abertura a novos iogurtes; isso não constitui auditoria das colunas. O depósito declara CC BY-NC-ND 4.0. A fonte foi catalogada e os microdados permanecem fora da candidata. Para completar a auditoria, disponibilize o ODS e o TXT da v1 e confirme as permissões para armazenar e compartilhar uma transformação.

- [Tabela oficial de consumo do IBGE](https://www.ibge.gov.br/biblioteca/visualizacao/livros/liv101742.pdf)
- [Arquivos oficiais da POF](https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2017_2018/Microdados/)
- [Dataverse RODBUK](https://uek.rodbuk.pl/dataset.xhtml?persistentId=doi:10.58116/UEK/PUBLZH)
