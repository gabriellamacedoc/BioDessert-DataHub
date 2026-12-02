# Hospedagem pública da API 3.1.0

## Escolha para demonstração

| Opção | Avaliação |
| --- | --- |
| Render Web Service Free | Recomendado para a demonstração. Executa o Dockerfile, fornece HTTPS gerenciado e aceita arquivo de segredo em runtime. O sistema de arquivos é efêmero e a instância pode hibernar após inatividade. O SQLite de leitura é recriado na inicialização. [Plano gratuito](https://render.com/docs/free) · [Arquivos de segredo](https://render.com/docs/configure-environment-variables) |
| PythonAnywhere gratuito | Alternativa com HTTPS e armazenamento da conta. A configuração ASGI é beta e instalada manualmente. Confirme a disponibilidade do Python 3.14 e a compatibilidade das dependências antes de optar por esse caminho. [Planos](https://www.pythonanywhere.com/pricing/) · [ASGI](https://help.pythonanywhere.com/pages/ASGICommandLine/) |
| Hugging Face Docker Spaces | Alternativa de contêiner em CPU gratuita. A visibilidade do Space afeta a visibilidade da aplicação e do código. Qualquer uso exige verificar antes se a configuração preserva o caráter privado do repositório com o acesso desejado à API. [Visibilidade e hardware](https://huggingface.co/docs/hub/spaces-overview) |

## Preparar o pacote científico

Quando a cópia agregada estiver aprovada para publicação, use o empacotador a partir da raiz do repositório.

```sh
.venv/bin/python -B -m scripts.preparar_freire_publico data/freire-publico.b64
```

O comando verifica o SHA-256 da origem auditada e cria um novo SQLite com as dez tabelas e os campos da lista de permissão das evidências agregadas. O arquivo Base64 fica em `data/`, fora do Git, com permissão local 0600. Base64 é codificação. Trate o arquivo como material de implantação. O comando imprime o SHA-256 do SQLite decodificado. Use esse hash na configuração.

A referência bibliográfica e o desenho do estudo são verificáveis na publicação indexada. A conferência nova, linha a linha, de valores, denominadores, unidades, páginas, tabelas e figuras depende de acesso autorizado ao texto integral. O pacote candidato preserva os nulos, as aproximações e as inconsistências explicitadas na extração existente. Sua disponibilização depende de autorização para a cópia agregada. [Artigo no PubMed](https://pubmed.ncbi.nlm.nih.gov/41352800/)

## Configuração no Render após aprovação

1. Conecte somente o repositório privado necessário. Crie um **Web Service Free** com runtime **Docker** e mantenha o deploy automático desativado para a homologação. O Dockerfile inclui o código, os recursos estáticos e a publicação nacional da POF. O contexto exclui `data/`, backups, bancos, downloads e histórico Git.
2. Cadastre o arquivo de segredo `freire-publico.b64` e a variável `BIODESSERT_FREIRE_SHA256`. A inicialização confere o hash, usa um SQLite temporário somente para leitura e força o modo público. Configure a verificação de saúde em `/pof/publico`.
3. Mantenha `BIODESSERT_CORS_ORIGINS` vazio até a primeira integração que precise de acesso pelo navegador. Se necessário, informe apenas as origens HTTPS exatas aprovadas, separadas por vírgulas, sem caminho nem curinga. A aplicação permite GET sem credenciais para as origens autorizadas. Clientes de servidor usam HTTPS diretamente. CORS define a leitura pelo navegador e o serviço publicado fica acessível ao público.
4. Em outra rede, execute `python -B tests/verificar_integracao_publica.py URL_HTTPS`. Com CORS configurado, acrescente `--origem ORIGEM_HTTPS_APROVADA`. Abra o painel, Swagger e ReDoc no navegador e só compartilhe o endereço após a homologação externa.

Para um ensaio local, defina `BIODESSERT_FREIRE_SECRET` para o caminho do arquivo candidato, `BIODESSERT_FREIRE_SHA256` para o hash impresso e `BIODESSERT_HOST=127.0.0.1`. Execute `.venv/bin/python -B -m deploy.publico`. A porta padrão do ensaio é 8008.
