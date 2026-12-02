# Homologação local do BioDessert-DataHub 3.1.0

Entrega baseada na auditoria de 02/12/2026, registrada no commit `ac77745`. A versão está homologada para demonstração local e preparada para ensaio de hospedagem. O compartilhamento de uma URL HTTPS depende de aprovação e validação externa.

| Área | Evidência |
| --- | --- |
| API | Esquemas de resposta nas 35 operações locais e 5 públicas do OpenAPI. O caminho parametrizado da POF mapeia oito indicadores. O contrato de avaliações inclui HTTP 415. Os exemplos da POF usam valores da revisão homologada. |
| Dados | As duas bases SQLite e os derivados auditados continuam com seus hashes de origem. A publicação nacional usa a cópia de 30/11/2026. Os oito arquivos canônicos do IBGE verificados em 02/12 têm o mesmo SHA-256. O recorte tem 20.130 linhas, 74 códigos e 13.013 UCs. As 636 linhas de classificação incerta continuam separadas. |
| Metodologia | O dashboard apresenta aquisição e ocorrência na POF, desembolso nas formas monetárias, hábitos declarados e preferências declaradas no estudo científico. Valores aproximados, conflitos e hipóteses continuam identificados. |
| Testes | 53 testes automatizados passaram, incluindo os novos casos de contrato, CORS e preservação do pacote agregado. O Chrome validou seis páginas locais e cinco públicas a 1.440 e 390 px, com filtros, navegação, dados conferidos e cenário de falha parcial. |
| Publicação | Um consumidor HTTP independente verificou localmente as cinco rotas públicas, a configuração de CORS e a ausência das rotas de detalhe e dos arquivos restritos. Dashboard, Swagger, ReDoc e OpenAPI responderam. Swagger e ReDoc também foram renderizados no Chrome. Uma verificação adicional recebeu HTTP 200 nas 42 consultas concretas locais e nas 5 públicas. O build no provedor e os testes em rede externa ficam para a etapa autorizada de hospedagem. |

A POF usa pesos no cálculo das estimativas pontuais. A média mensal do recorte conservador é R$ 13,90 por UC no domínio nacional, incluindo UCs sem registro no denominador. A precisão estatística ainda é indeterminada. A cópia científica auditada tem 84 registros agregados ou documentais. A verificação nova pelo PDF e a autorização de disponibilização do pacote são tratadas no [guia de hospedagem](hospedagem-publica.md).

## Reproduzir

```sh
.venv/bin/python -B -m unittest discover -s tests -v
```

A partir de uma máquina consumidora, execute `python -B tests/verificar_integracao_publica.py URL_BASE`. O [guia da Frente C](guia-api-frente-c.md) descreve a superfície pública e os exemplos de uso.

[Comparativo de revisões da POF](pof-comparacao-2026-12-02.md) · [Homologação histórica 3.0.0](homologacao-3.0.0.md)

## Refinamento para entrega local

O refinamento parte de `ca9ccd3` e mantém os bancos, as fontes, os filtros, as rotas e os contratos existentes. O [README](../README.md) apresenta a prévia agregada e a execução completa. A hospedagem está suspensa.

- **Instalação limpa no macOS.** Em clone isolado e ambiente Python 3.14 novo, as dependências foram instaladas e passaram em `pip check`. A prévia respondeu sem os bancos locais. Com os oito originais homologados disponíveis, a sequência de coleta, diagnóstico e construção reproduziu os totais. A cópia científica local autorizou a verificação das consultas a Freire e do catálogo de 255 campos.
- **Banco e indicadores.** A regressão compara totais, ponderações, denominadores e deduplicação com o SQLite. O resumo nacional conservador permanece em R$ 13,90 por UC por mês e as evidências de sabores continuam em menções com denominador da medida nulo.
- **Desempenho local.** Sete requisições ASGI sequenciais por consulta, no ambiente de desenvolvimento. As medianas foram 2.463 ms no catálogo completo, 235 ms com `base=pof&prioridade=analitico_prioritario`, 800 ms no painel legado e 97 ms no resumo econômico. As medições sustentam a recomendação de consultas filtradas ou específicas. Os tempos variam conforme o ambiente e a carga.
- **Integração.** O [guia](guia-api-frente-c.md) indica a primeira consulta por finalidade e propõe a troca de evidências agregadas com tamanho amostral e denominador da medida separados. O repositório do Daniel permanece independente e serve de referência para a comparação de métodos.
- **Regressão final.** Os 53 testes anteriores e uma nova verificação OpenAPI passaram. As 42 consultas concretas locais e cinco públicas retornaram HTTP 200 com as bases instaladas. Os dois bancos passaram em verificação de integridade e os 21 hashes locais conferiram.
- **Interface e exemplos.** Em Chrome, as seis páginas locais e cinco públicas passaram a 1.440 e 390 px. A validação conferiu filtros, paginação, ordenação, proveniência, estados parciais e o inventário por fonte exibido no catálogo. Os exemplos do guia em Python e JavaScript foram executados por HTTP. O exemplo de Freire devolveu 50 menções para morango e denominador nulo.
