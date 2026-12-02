# Comparação da POF 2024–2025 entre 30/11 e 02/12/2026

**Resultado.** Os oito arquivos canônicos são idênticos à cópia homologada. Nenhum indicador sofre impacto pela cópia disponibilizada em 02/12.

A referência local é o manifesto da revisão de 30/11/2026, preservada no projeto. Em 02/12 o índice do IBGE mostrou data de modificação de 02/12 para sete dos nomes canônicos. Os arquivos com sufixo de 27/11 no FTP são versões históricas fora do conjunto comparado. As datas no índice indicam publicação no servidor. O critério para detectar mudança de conteúdo é o SHA-256. [Manifesto homologado](../recursos/pof/originais.json) · [Índice oficial do IBGE](https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/)

| Arquivo | Data exibida no índice | Comparação com a cópia homologada | Indicadores que dependeriam de uma alteração |
| --- | --- | --- | --- |
| `Cadastro_de_Produtos.zip` | 27/11 | SHA-256 idêntico | Códigos, nomes, classificação do recorte e agregados por categoria |
| `Dados.zip` | 02/12 | SHA-256 idêntico | Aquisições, ocorrências, despesas, desembolso, estimativas ponderadas, perfis e regras de divulgação |
| `Documentacao.zip` | 02/12 | SHA-256 idêntico | Layouts, interpretação das variáveis e parâmetros da construção |
| Leia-me de microdados | 02/12 | SHA-256 idêntico | Proveniência, escopo e limites da divulgação |
| `Memoria_de_Calculo.zip` | 02/12 | SHA-256 idêntico | Regras oficiais usadas para interpretar a estimação |
| `Porgramas_de_Leitura.zip` | 02/12 | SHA-256 idêntico | Leitura e validação dos layouts |
| `Questionarios.zip` | 02/12 | SHA-256 idêntico | Interpretação dos instrumentos de coleta |
| `Tradutores_das_Tabelas.zip` | 02/12 | SHA-256 idêntico | Descrições e contexto das categorias |

O download completo de `Dados.zip` teve 144.117.405 bytes e SHA-256 `803a09334e08b89048c97c7219e3c501c8a2a566b44276e9244158909195c1a1`. O inventário interno também coincidiu em nomes, tamanho descompactado e CRC de cada entrada.

O checksum do backup histórico `data/backups/biodessert-antes-pof.tar.gz` e os 21 hashes dos arquivos auditados foram verificados. A comparação usa os arquivos baixados em memória. O SQLite homologado, os originais locais, os derivados e o agregado versionado foram preservados.
