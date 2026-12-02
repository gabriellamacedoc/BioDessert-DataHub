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
