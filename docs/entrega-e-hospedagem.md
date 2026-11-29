# Entrega e hospedagem restrita

## Escopo

A interface aprovada resulta da cadeia 6 → 6.1 → 6.2. A integração preserva o serviço FastAPI 2.2.0 e os 27 caminhos GET. A matriz abaixo separa o que pode ser exportado do que ainda depende de revisão. A publicação do código em GitHub privado é independente do compartilhamento de dados.

| Fonte ou conjunto | Tratamento nesta entrega |
|---|---|
| Catálogo v2.1 Open Food Facts | Exportação independente, com atribuição, ODbL 1.0 e sem anexar imagens. A licença se aplica aos formatos CSV, Excel e SQLite derivados. |
| NHANES 2017–2018 | Somente os 37 agregados descritivos para estatística ou relato. Sem identificadores, linhas individuais ou vínculos com outras fontes. |
| Ciência consolidada, Freire, catálogo complementar e preços de varejo, agregados Amazon | Operação local preservada. Redistribuição em lote retida até confirmação por fonte, incluindo extratos, observações comerciais e bases derivadas. O dicionário pode acompanhar a entrega como metadado, sem copiar valores de linhas retidas. |
| POF, hipóteses, PDFs, capturas de origem, dados individuais, arquivos científicos pendentes, bancos originais e auditorias | Permanecem locais. Arquivos de consulta autorizada em outros contextos não são, por si só, autorização para incluir extratos na entrega. |

Fontes de condições de uso: [Open Food Facts](https://support.openfoodfacts.org/help/en-gb/12-api-data-reuse/94-are-there-conditions-to-use-the-api), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) e [Acordo NCHS](https://www.cdc.gov/nchs/policy/data-user-agreement.html).

## Alternativas de hospedagem

**A. Estática.** GitHub Pages serve HTML, CSS e JavaScript. A interface atual busca endpoints FastAPI e precisa de um adaptador que reproduza as consultas, a paginação e os filtros para funcionar a partir de arquivos estáticos. Cada JSON entregue ao navegador ficaria disponível a quem tiver acesso ao site. A modalidade privada de Pages exige organização com GitHub Enterprise Cloud. A visibilidade privada do repositório pessoal, por si só, não resolve a visibilidade do site. [GitHub Pages privado](https://docs.github.com/en/enterprise-cloud@latest/pages/getting-started-with-github-pages/about-privately-published-github-pages-sites)

**B. Aplicação completa, recomendada.** Use FastAPI e SQLite somente leitura em uma VM institucional gerenciada, atrás de HTTPS e autenticação institucional ou proxy com lista de usuários autorizados. A identidade deve proteger todo o caminho do navegador à API, incluindo arquivos estáticos, Swagger e endpoints. Use rede privada entre proxy e aplicação. Se houver conta institucional sem custo marginal, esta opção preserva a experiência aprovada sem depender do computador pessoal. Um serviço Python gratuito como Render pode servir para uma homologação sintética, mas o serviço web padrão é acessível externamente, suspende por inatividade e seu sistema de arquivos local é efêmero. Uma hospedagem real exige provisionamento e um meio autorizado para os dados que sobrevivam a reinícios. [Render Web Services](https://render.com/docs/web-services) · [Limites do plano gratuito](https://render.com/docs/free)

## Procedimento para o administrador de hospedagem

1. Disponibilizar uma VM Python 3.14 ou contêiner e um domínio HTTPS dentro de um ambiente institucional ou conta já aprovada. Confirmar custo, política de backup e quem administra o acesso.
2. Criar um grupo de leitura no provedor de identidade e fornecer os endereços de e-mail autorizados. Bloquear acesso direto ao processo Uvicorn pelo firewall ou bind de loopback. O proxy deve proteger dashboard, API, Swagger e estáticos.
3. Usar o clone privado ou o pacote de código fornecido. Instalar `requirements.txt`, gerar os três bancos de demonstração em diretório novo com `python -m scripts.inicializar_demo CAMINHO` e apontar as três variáveis de `.env.example` para essa geração. A interface sinaliza demonstração e omite os indicadores de pesquisa que exigem a distribuição estável.
4. Iniciar `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` quando o proxy roda na mesma VM. Validar com usuário do grupo e com sessão anônima. A sessão anônima deve receber desafio de login ou recusa em todas as rotas. Usar uma identidade de implantação sem permissão de escrita no GitHub.
5. Para dados reais, obter a liberação dos componentes ainda retidos e produzir cópias somente leitura cujo escopo corresponda ao autorizado. Conferir os hashes e executar a matriz de testes antes de trocar o ambiente de demonstração. A entrega parcial de CSV/XLSX não substitui a distribuição exigida pela interface completa.
6. Após homologar acesso, informar o endereço real ao grupo. Esta etapa não cria domínio, conta, login ou convite.

No repositório privado de conta pessoal, colaboradores podem ler e gravar. Para código em modo somente leitura, use uma organização com a função **Read**, se uma transferência ou outro repositório forem aprovados, ou distribua somente o pacote autorizado pelo canal institucional. A conta atual não será transferida. [Acesso em repositórios pessoais](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository) · [Papéis em organizações](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization)
