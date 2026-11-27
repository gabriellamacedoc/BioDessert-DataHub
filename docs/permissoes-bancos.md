# Permissões dos bancos SQLite

A API 2.2.0 abre o catálogo e o banco científico com a opção SQLite `mode=ro`. Esse limite é aplicado pela conexão. As permissões do sistema de arquivos determinam o que outros processos podem ler ou gravar.

Na árvore de trabalho isolada, os dois bancos de consulta foram revisados para `0600`. O diretório privado de teste do catálogo ficou em `0700`. A auditoria manteve os modos dos bancos originais. No projeto principal, o catálogo observado tem `0644`; o banco científico tem `0600` e o diretório que guarda os backups tem `0700`.

Para uma futura implantação, publique cópias verificadas com uma conta de publicação distinta da conta de serviço. Use diretório `0750` e arquivos `0640`, com o serviço pertencendo somente ao grupo leitor, ou monte o volume de dados somente para leitura. O serviço precisa ler os arquivos e atravessar os diretórios. A conta de serviço também precisa ficar sem permissão de alterar o diretório do arquivo, para evitar substituição ou exclusão. Mantenha credenciais do serviço fora da árvore versionada e registre as permissões na implantação.

Faça a ativação em uma cópia validada, com caminho configurado explicitamente para o catálogo, mantendo a cópia anterior disponível para retorno. Verifique permissões e integridade antes de iniciar o serviço. Para o pacote científico, preserve os arquivos como uma unidade e registre o checksum do SQLite publicado.
