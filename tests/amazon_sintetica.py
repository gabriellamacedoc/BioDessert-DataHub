"""SQLite fictício para testes de contrato e da interface Amazon."""
import sqlite3
from contextlib import closing


def banco_sintetico(caminho):
    with closing(sqlite3.connect(caminho)) as db:
        db.executescript("""
        PRAGMA user_version=1;
        CREATE TABLE artefato_oficial(codigo TEXT);
        CREATE TABLE familia(parent_asin TEXT, titulo TEXT, loja TEXT);
        CREATE TABLE classificacao_produto(parent_asin TEXT, estado TEXT, base TEXT, alegacao TEXT, confianca TEXT);
        CREATE TABLE tipo_produto(parent_asin TEXT, rotulo TEXT, posicao INTEGER);
        CREATE TABLE revisao_produto(parent_asin TEXT);
        CREATE TABLE perfil_avaliacoes(parent_asin TEXT, categoria TEXT, coorte TEXT);
        CREATE TABLE avaliacao(avaliacao_id TEXT, parent_asin TEXT, asin TEXT, nota REAL, data_utc TEXT,
                              elegivel_texto INTEGER, duplicata_exata INTEGER);
        CREATE TABLE revisao_avaliacao(avaliacao_id TEXT);
        CREATE TABLE variante(asin TEXT);
        CREATE TABLE evidencia(versao TEXT);
        CREATE TABLE tema(codigo TEXT, atributo_polaridade INTEGER);
        CREATE TABLE percepcao(avaliacao_id TEXT, atributo TEXT, polaridade TEXT,
                              polaridade_produto_provavel TEXT, versao TEXT);
        CREATE TABLE item_experiencia(avaliacao_id TEXT, tipo TEXT, versao TEXT);
        CREATE TABLE beneficio_percebido(avaliacao_id TEXT, tipo_relato TEXT, validade_clinica TEXT);
        CREATE TABLE grupo_comercial(codigo TEXT, natureza TEXT);
        CREATE TABLE fato_comercial(parent_asin TEXT, grupo TEXT, natureza TEXT, campo_origem TEXT,
                                    valor_json TEXT, trecho TEXT, fato_id TEXT);
        CREATE TABLE versao(codigo TEXT, etapa INTEGER, natureza TEXT, descricao TEXT);
        CREATE TABLE dicionario_dados(relacao TEXT, variavel TEXT, tipo_sql TEXT, descricao TEXT, unidade TEXT,
            origem TEXT, metodo_extracao TEXT, valores_permitidos TEXT, permite_ausencia TEXT,
            total INTEGER, preenchidos INTEGER, cobertura_pct REAL, limitacoes TEXT, estado_validacao TEXT);
        CREATE TABLE metrica_tema(metodo TEXT, versao_teste TEXT, tema TEXT, arquivo TEXT,
            avaliacoes_n INTEGER, decisoes_n INTEGER, positivos_referencia INTEGER, positivos_previstos INTEGER,
            vp INTEGER, fp INTEGER, fn INTEGER, vn INTEGER, precisao_pct REAL, revocacao_pct REAL, f1_pct REAL);
        CREATE TABLE auditoria_polaridade(atributo TEXT, resultado TEXT);
        CREATE VIEW v_qualidade_cobertura AS SELECT 'ficcao.csv' AS arquivo,'teste' AS versao,1 AS linha,
            'marcas' AS indicador,'{"preenchidos":1,"total":2}' AS dados_json;
        INSERT INTO artefato_oficial VALUES ('avaliacoes');
        INSERT INTO familia VALUES ('ZZ00000001','Iogurte fictício','Loja fictícia'),
                                  ('ZZ00000002','Pudim fictício',NULL);
        INSERT INTO classificacao_produto VALUES
            ('ZZ00000001','direto','lactea','alegacao_comercial','alta'),
            ('ZZ00000002','direto','lactea',NULL,'alta');
        INSERT INTO tipo_produto VALUES ('ZZ00000001','iogurte',0),('ZZ00000001','sobremesa_lactea',1),
                                        ('ZZ00000002','pudim',0);
        INSERT INTO revisao_produto SELECT parent_asin FROM familia;
        INSERT INTO perfil_avaliacoes VALUES ('ZZ00000001','iogurte','etapa2'),
                                            ('ZZ00000002','pudim','nova_sem_rotulo_iogurte');
        INSERT INTO variante VALUES ('ZZ00000001'),('ZZ00000003');
        INSERT INTO avaliacao VALUES ('r1','ZZ00000001','ZZ00000001',5,'2023-01-01',1,0),
                                      ('r2','ZZ00000002','ZZ00000003',4,'2023-01-02',1,0),
                                      ('r3','ZZ00000002','ZZ00000003',4,'2023-01-02',0,1);
        INSERT INTO revisao_avaliacao VALUES ('r2');
        INSERT INTO evidencia VALUES ('etapa4'),('contextual_e5');
        INSERT INTO tema VALUES ('sabor',1);
        INSERT INTO percepcao VALUES ('r2','sabor','positiva','positiva','contextual_e5');
        INSERT INTO item_experiencia VALUES ('r2','sugestao_melhoria','contextual_e5');
        INSERT INTO beneficio_percebido VALUES ('r2','relato_sintetico','nao_avaliada');
        INSERT INTO grupo_comercial VALUES ('marca','caracteristica');
        INSERT INTO fato_comercial VALUES
            ('ZZ00000001','marca','projecao_original','details','"Marca fictícia"',NULL,'f1');
        INSERT INTO versao VALUES ('contextual_e5',5,'automatizada','Regras sintéticas');
        INSERT INTO dicionario_dados VALUES
            ('v_qualidade_cobertura','linha','INTEGER','Linha','registro','ficção','teste',
             'inteiro','não',1,1,100,'Amostra sintética','teste');
        INSERT INTO metrica_tema VALUES ('contextual_e5','teste','sabor','ficcao.csv',1,1,1,1,1,0,0,0,100,100,100);
        INSERT INTO auditoria_polaridade VALUES ('sabor','coincide');
        """)
        db.commit()
