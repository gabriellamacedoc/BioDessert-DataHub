# Distribuição e reconstrução dos dados

## Catálogo de produtos v2

O snapshot de referência contém 298 registros, 22 consultas registradas e três falhas. A coleta combina registros da base anterior de 113 produtos com consultas à Open Food Facts, licenciada sob ODbL. O JSON bruto contém os resultados e as falhas por categoria e página. A data de extração registrada é `2026-11-26T02:43:18.123449+00:00` em UTC. O [arquivo de checksums](snapshot-v2.sha256) identifica o JSON original e o CSV distribuível de referência.

O Git deve conter código, testes, configuração, documentação, checksums e figuras da pesquisa. O pacote de dados deve ser conservado separadamente em armazenamento do projeto, com a licença e a atribuição da Open Food Facts. O JSON bruto permite reconstruir o catálogo. Para reproduzir a suíte com as mesmas referências, distribua também os CSVs tratado, validado, enriquecido e consolidado, da mesma versão. Se houver apenas o JSON bruto, reconstrua os CSVs antes de rodar os testes. Mantenha backups SQLite em armazenamento de recuperação do projeto se precisar conservar os IDs internos da instância original. Cópias de trabalho, caches, bancos, dados brutos, processados e respostas individuais ficam fora do Git.

## Reconstruir em outra máquina

1. Obtenha o código, instale as dependências do README e restaure o pacote do catálogo nas pastas indicadas.
2. Valide o pacote original com `shasum -a 256 -c docs/snapshot-v2.sha256` no macOS ou `sha256sum -c docs/snapshot-v2.sha256` no Linux. Os checksums do manifesto identificam os arquivos originais distribuídos. Ferramentas de exportação podem serializar floats com pequenas diferenças.
3. Para regenerar os arquivos do catálogo, execute `python -m scripts.processar_base_v2 --saida data/reproducao_v2`. Para montar a base inteira usada nos testes a partir apenas do bruto, escolha `--saida data/processed` se essa pasta ainda não existir.
4. Restaure o SQLite v2.0 de referência para preservar os IDs exatos entre máquinas. Para reconstruir um banco de trabalho apenas com o CSV, indique o destino explicitamente, por exemplo `python -m scripts.popular_banco --csv data/reproducao_v2/base_consolidada_v2.csv --banco data/reproducao_v2/produtos.db`. O importador cria o banco se necessário e faz backup antes de atualizar um banco existente. Uma reconstrução a partir do CSV pode atribuir IDs diferentes dos da instância original.
5. Restaure o pacote curado v2.1 ou gere-o com `python -m scripts.curar_base_v21 --banco-origem data/biodessert.db`, partindo de um destino ausente. A [nota da versão](base-curada-v2-1.md) tem os detalhes de reprodução.
6. Confira o banco ativo com `sqlite3 -readonly data/processed/curada_v2_1/biodessert_v2_1.db 'PRAGMA integrity_check;'` e execute a suíte.

O catálogo padrão é o banco curado v2.1. A variável `BIODESSERT_DB_PATH` permite apontar a API e o gerador de gráficos para outra cópia SQLite. Distribua o pacote de curadoria junto com seu manifesto e mantenha disponível o pacote de referência v2.0.

## Novas coletas

Quando autorizada uma nova coleta, use `python -m scripts.ampliar_coleta --versao v2.1`. O coletor lê a referência v2 por padrão. Para usar outro snapshot como ponto de partida, passe `--anterior`. Cada execução cria `data/raw/snapshots/<versão>/<data UTC>/<instante UTC>/` ou um diretório equivalente sob `--saida`. `progresso.json` registra as etapas intermediárias da execução. Considere a coleta concluída quando houver `snapshot.json` e `manifesto.json` com checksum correspondente. O manifesto registra fonte, licença, quantidade de registros, falhas de coleta e checksum do snapshot anterior.

Antes de importar um novo recorte, processe-o com `python -m scripts.processar_base_v2 --bruto CAMINHO_DO_SNAPSHOT --saida DIRETORIO_NOVO` e compare os resultados. O catálogo em produção local só muda quando o importador é executado no banco ativo.

Os scripts históricos `extrair_open_food_facts` e `extrair_base_ampliada` interrompem a execução se o respectivo snapshot original já existir. Use o coletor versionado para novas coletas.
