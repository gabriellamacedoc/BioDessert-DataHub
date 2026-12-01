PRAGMA foreign_keys = ON;
CREATE TABLE domicilios (
    cod_upa TEXT NOT NULL, num_dom TEXT NOT NULL, uf TEXT NOT NULL, estrato TEXT NOT NULL,
    situacao TEXT NOT NULL CHECK(situacao IN ('1','2')),
    peso REAL NOT NULL CHECK(peso > 0), peso_final REAL NOT NULL CHECK(peso_final > 0),
    PRIMARY KEY (cod_upa,num_dom)
);
CREATE TABLE unidades_consumo (
    cod_upa TEXT NOT NULL, num_dom TEXT NOT NULL, num_uc TEXT NOT NULL, renda_centavos INTEGER,
    PRIMARY KEY (cod_upa,num_dom,num_uc),
    FOREIGN KEY (cod_upa,num_dom) REFERENCES domicilios
);
CREATE TABLE moradores (
    cod_upa TEXT NOT NULL, num_dom TEXT NOT NULL, num_uc TEXT NOT NULL, cod_informante TEXT NOT NULL,
    condicao_uc TEXT, presenca TEXT, idade INTEGER, sexo_nascimento TEXT,
    PRIMARY KEY (cod_upa,num_dom,num_uc,cod_informante),
    FOREIGN KEY (cod_upa,num_dom,num_uc) REFERENCES unidades_consumo
);
CREATE TABLE produtos (
    v9001 TEXT NOT NULL PRIMARY KEY, descricao TEXT NOT NULL, categoria TEXT NOT NULL,
    contexto TEXT NOT NULL, grupo_ibge TEXT NOT NULL, subgrupo_ibge TEXT NOT NULL,
    recorte TEXT NOT NULL CHECK(recorte IN ('conservador','incerto'))
);
CREATE TABLE formas_aquisicao (
    codigo INTEGER PRIMARY KEY, descricao TEXT NOT NULL, monetaria INTEGER CHECK(monetaria IN (0,1))
);
INSERT INTO formas_aquisicao VALUES
    (1,'Monetária à vista para a própria UC',1),(2,'Monetária à vista para outra UC',1),
    (3,'Monetária a prazo para a própria UC',1),(4,'Monetária a prazo para outra UC',1),
    (5,'Cartão de crédito à vista para a própria UC',1),(6,'Cartão de crédito à vista para outra UC',1),
    (7,'Doação ou fornecimento pelo governo',0),(8,'Doação ou fornecimento por outros',0),
    (9,'Retirada do negócio',0),(10,'Troca',0),(11,'Produção própria',0),(12,'Outra',NULL);

CREATE TABLE aquisicoes (
    id TEXT PRIMARY KEY NOT NULL,
    modulo TEXT NOT NULL CHECK(modulo IN ('CADERNETA_COLETIVA','DESPESA_INDIVIDUAL')),
    cod_upa TEXT NOT NULL, num_dom TEXT NOT NULL, num_uc TEXT NOT NULL, cod_informante TEXT,
    quadro INTEGER NOT NULL, seq TEXT NOT NULL, seq_pai TEXT,
    v9001 TEXT NOT NULL REFERENCES produtos,
    v9002 INTEGER NOT NULL REFERENCES formas_aquisicao,
    valor_corrente_centavos INTEGER, valor_deflacionado_centavos INTEGER NOT NULL,
    deflator REAL, imputado INTEGER NOT NULL CHECK(imputado IN (0,1)),
    fator_anualizacao INTEGER NOT NULL, ultimo_mes INTEGER, numero_meses INTEGER,
    estado_valor_corrente TEXT NOT NULL CHECK(estado_valor_corrente IN ('informado','ausente','ignorado')),
    CHECK ((modulo = 'CADERNETA_COLETIVA' AND cod_informante IS NULL)
        OR (modulo = 'DESPESA_INDIVIDUAL' AND cod_informante IS NOT NULL)),
    FOREIGN KEY (cod_upa,num_dom,num_uc) REFERENCES unidades_consumo,
    FOREIGN KEY (cod_upa,num_dom,num_uc,cod_informante) REFERENCES moradores
);
CREATE UNIQUE INDEX pk_aquisicoes_ibge ON aquisicoes(modulo,cod_upa,num_dom,num_uc,COALESCE(cod_informante,''),quadro,seq);
CREATE INDEX produto_aquisicoes ON aquisicoes(v9001);

CREATE TABLE classificacao_incerta (
    id TEXT PRIMARY KEY NOT NULL,
    modulo TEXT NOT NULL CHECK(modulo IN ('CADERNETA_COLETIVA','DESPESA_INDIVIDUAL')),
    cod_upa TEXT NOT NULL, num_dom TEXT NOT NULL, num_uc TEXT NOT NULL, cod_informante TEXT,
    quadro INTEGER NOT NULL, seq TEXT NOT NULL, seq_pai TEXT,
    v9001 TEXT NOT NULL REFERENCES produtos,
    v9002 INTEGER NOT NULL REFERENCES formas_aquisicao,
    valor_corrente_centavos INTEGER, valor_deflacionado_centavos INTEGER NOT NULL,
    deflator REAL, imputado INTEGER NOT NULL CHECK(imputado IN (0,1)),
    fator_anualizacao INTEGER NOT NULL, ultimo_mes INTEGER, numero_meses INTEGER,
    estado_valor_corrente TEXT NOT NULL CHECK(estado_valor_corrente IN ('informado','ausente','ignorado')),
    CHECK ((modulo = 'CADERNETA_COLETIVA' AND cod_informante IS NULL)
        OR (modulo = 'DESPESA_INDIVIDUAL' AND cod_informante IS NOT NULL)),
    FOREIGN KEY (cod_upa,num_dom,num_uc) REFERENCES unidades_consumo,
    FOREIGN KEY (cod_upa,num_dom,num_uc,cod_informante) REFERENCES moradores
);
CREATE UNIQUE INDEX pk_classificacao_incerta_ibge ON classificacao_incerta(modulo,cod_upa,num_dom,num_uc,COALESCE(cod_informante,''),quadro,seq);
CREATE INDEX produto_classificacao_incerta ON classificacao_incerta(v9001);
