CREATE TABLE ofertas_varejo (
    observacao INTEGER PRIMARY KEY REFERENCES observacoes_comerciais(id),
    sku TEXT NOT NULL,
    estabelecimento TEXT NOT NULL,
    marca TEXT NOT NULL,
    categoria TEXT NOT NULL,
    sabor TEXT,
    disponibilidade TEXT NOT NULL,
    alegacao_documentada TEXT,
    url_produto TEXT NOT NULL UNIQUE
);
CREATE VIEW ofertas_varejo_detalhadas AS
SELECT o.*, v.sku,v.estabelecimento,v.marca,v.categoria,v.sabor,v.disponibilidade,v.alegacao_documentada,v.url_produto,
       CASE WHEN o.unidade='g' THEN round(o.preco*100/o.quantidade,2) END AS preco_por_100g,
       CASE WHEN o.unidade='ml' THEN round(o.preco*100/o.quantidade,2) END AS preco_por_100ml
FROM observacoes_comerciais o JOIN ofertas_varejo v ON v.observacao=o.id;
CREATE TABLE indicadores_mercado (
    id INTEGER PRIMARY KEY,
    instituicao TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK(tipo IN ('estatística oficial','balanço setorial','indicador setorial',
        'estimativa comercial citada','monitoramento digital','estudo prospectivo','material promocional')),
    periodo TEXT NOT NULL,
    data_consulta TEXT NOT NULL,
    abrangencia TEXT NOT NULL,
    metodo TEXT NOT NULL,
    indicador TEXT NOT NULL,
    valor REAL,
    unidade TEXT,
    fonte TEXT NOT NULL REFERENCES fontes_dados(url),
    origem TEXT NOT NULL,
    limite TEXT NOT NULL,
    CHECK((valor IS NULL)=(unidade IS NULL)),
    UNIQUE(fonte,periodo,indicador)
);
CREATE TABLE auditoria_microfontes (
    fonte TEXT PRIMARY KEY REFERENCES fontes_dados(url),
    titulo TEXT NOT NULL,
    repositorio TEXT NOT NULL,
    condicoes TEXT NOT NULL,
    disponibilidade TEXT NOT NULL,
    decisao TEXT NOT NULL,
    linhas_importadas INTEGER NOT NULL DEFAULT 0 CHECK(linhas_importadas>=0)
) WITHOUT ROWID;
CREATE TABLE protocolo_hipoteses (
    hipotese INTEGER PRIMARY KEY REFERENCES hipoteses_pesquisa(id),
    teste_previsto TEXT NOT NULL
);
CREATE TABLE fundamentos_hipoteses (
    id INTEGER PRIMARY KEY,
    hipotese INTEGER NOT NULL REFERENCES hipoteses_pesquisa(id),
    papel TEXT NOT NULL CHECK(papel IN ('favorável','limitação ou divergência')),
    estudo INTEGER REFERENCES estudos_cientificos(id),
    fonte TEXT REFERENCES fontes_dados(url),
    descricao TEXT NOT NULL,
    CHECK((estudo IS NULL)!=(fonte IS NULL)),
    UNIQUE(hipotese,papel)
);
