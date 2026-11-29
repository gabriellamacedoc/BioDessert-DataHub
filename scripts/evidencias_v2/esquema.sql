CREATE UNIQUE INDEX estudos_doi_normalizado ON estudos_cientificos(lower(trim(doi))) WHERE doi IS NOT NULL;
CREATE TABLE fontes_dados (
    estudo INTEGER REFERENCES estudos_cientificos(id),
    codigo TEXT NOT NULL,
    url TEXT PRIMARY KEY NOT NULL,
    tipo TEXT NOT NULL,
    licenca TEXT,
    sha256 TEXT CHECK (sha256 IS NULL OR length(sha256)=64),
    acesso TEXT NOT NULL,
    UNIQUE(estudo,codigo),
    UNIQUE(estudo,url)
);
CREATE TABLE amostras_estudo (
    estudo INTEGER REFERENCES estudos_cientificos(id),
    codigo TEXT,
    pais TEXT NOT NULL,
    populacao TEXT NOT NULL,
    unidade TEXT NOT NULL,
    n INTEGER CHECK(n>0),
    origem TEXT NOT NULL,
    PRIMARY KEY(estudo,codigo)
) WITHOUT ROWID;
CREATE TABLE etapas_estudo (
    estudo INTEGER,
    codigo TEXT,
    amostra TEXT NOT NULL,
    metodo TEXT NOT NULL,
    origem TEXT NOT NULL,
    PRIMARY KEY(estudo,codigo),
    FOREIGN KEY(estudo,amostra) REFERENCES amostras_estudo(estudo,codigo)
) WITHOUT ROWID;
CREATE TABLE produtos_avaliados (
    estudo INTEGER REFERENCES estudos_cientificos(id),
    codigo TEXT,
    categoria TEXT NOT NULL,
    descricao TEXT NOT NULL,
    origem TEXT NOT NULL,
    PRIMARY KEY(estudo,codigo)
) WITHOUT ROWID;
CREATE TABLE escalas_medicao (
    estudo INTEGER REFERENCES estudos_cientificos(id),
    codigo TEXT,
    minimo REAL NOT NULL,
    maximo REAL NOT NULL CHECK(maximo>minimo),
    ancoras TEXT NOT NULL,
    PRIMARY KEY(estudo,codigo)
) WITHOUT ROWID;
CREATE TABLE resultados_agregados (
    id INTEGER PRIMARY KEY,
    estudo INTEGER NOT NULL,
    etapa TEXT NOT NULL,
    produto TEXT,
    grupo TEXT,
    categoria TEXT NOT NULL,
    variavel TEXT NOT NULL,
    estatistica TEXT NOT NULL,
    valor REAL NOT NULL,
    unidade TEXT NOT NULL,
    escala TEXT,
    denominador INTEGER CHECK(denominador>0),
    fonte TEXT NOT NULL,
    origem TEXT NOT NULL,
    metodo_extracao TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('conferido','conflitante','aproximado')),
    nota TEXT,
    CHECK(unidade!='%' OR valor BETWEEN 0 AND 100),
    CHECK(unidade!='probabilidade' OR valor BETWEEN 0 AND 1),
    FOREIGN KEY(estudo,etapa) REFERENCES etapas_estudo(estudo,codigo),
    FOREIGN KEY(estudo,produto) REFERENCES produtos_avaliados(estudo,codigo),
    FOREIGN KEY(estudo,escala) REFERENCES escalas_medicao(estudo,codigo),
    FOREIGN KEY(estudo,fonte) REFERENCES fontes_dados(estudo,url)
);
CREATE UNIQUE INDEX resultados_identidade ON resultados_agregados(
    estudo,etapa,coalesce(produto,''),coalesce(grupo,''),categoria,variavel,estatistica,origem
);
CREATE TABLE achados_qualitativos (
    id INTEGER PRIMARY KEY,
    estudo INTEGER NOT NULL,
    etapa TEXT NOT NULL,
    categoria TEXT NOT NULL,
    sintese TEXT NOT NULL,
    fonte TEXT NOT NULL,
    origem TEXT NOT NULL,
    metodo_extracao TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('conferido','conflitante')),
    UNIQUE(estudo,etapa,categoria,origem,sintese),
    FOREIGN KEY(estudo,etapa) REFERENCES etapas_estudo(estudo,codigo),
    FOREIGN KEY(estudo,fonte) REFERENCES fontes_dados(estudo,url)
);
CREATE TABLE observacoes_comerciais (
    id INTEGER PRIMARY KEY,
    fonte TEXT NOT NULL REFERENCES fontes_dados(url),
    produto TEXT NOT NULL,
    data_observacao TEXT NOT NULL,
    praca TEXT NOT NULL,
    canal TEXT NOT NULL,
    preco REAL NOT NULL CHECK(preco>=0),
    moeda TEXT NOT NULL,
    quantidade REAL CHECK(quantidade>0),
    unidade TEXT,
    origem TEXT NOT NULL,
    UNIQUE(fonte,produto,data_observacao,praca,canal,origem)
);
CREATE TABLE conjuntos_microdados (
    id INTEGER PRIMARY KEY,
    fonte TEXT NOT NULL REFERENCES fontes_dados(url),
    versao TEXT NOT NULL,
    granularidade TEXT NOT NULL,
    dicionario TEXT NOT NULL,
    permissao_reutilizacao TEXT NOT NULL,
    UNIQUE(fonte,versao,granularidade)
);
CREATE TABLE respostas_individuais (
    conjunto INTEGER REFERENCES conjuntos_microdados(id),
    chave_local TEXT,
    evento TEXT,
    variavel TEXT,
    valor TEXT NOT NULL,
    origem TEXT NOT NULL,
    PRIMARY KEY(conjunto,chave_local,evento,variavel)
) WITHOUT ROWID;
CREATE TABLE hipoteses_pesquisa (
    id INTEGER PRIMARY KEY,
    enunciado TEXT UNIQUE NOT NULL,
    populacao_alvo TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE hipoteses_fontes (
    hipotese INTEGER REFERENCES hipoteses_pesquisa(id),
    estudo INTEGER REFERENCES estudos_cientificos(id),
    justificativa TEXT NOT NULL,
    PRIMARY KEY(hipotese,estudo)
) WITHOUT ROWID;
CREATE VIEW evidencias_extraidas AS
SELECT r.*, a.codigo AS amostra, a.n AS n_amostra, e.metodo AS metodo_estudo,
       s.doi, m.minimo, m.maximo, m.ancoras
FROM resultados_agregados r
JOIN estudos_cientificos s ON s.id=r.estudo
JOIN etapas_estudo e ON (e.estudo,e.codigo)=(r.estudo,r.etapa)
JOIN amostras_estudo a ON (a.estudo,a.codigo)=(e.estudo,e.amostra)
LEFT JOIN escalas_medicao m ON (m.estudo,m.codigo)=(r.estudo,r.escala);
