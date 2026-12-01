import itertools
import os
import sqlite3
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from unittest.mock import patch
from test_api import requisitar as req

db = sqlite3.connect('file:data/pof_2024_2025/tratados/pof.sqlite3?mode=ro', uri=True)
db.row_factory = sqlite3.Row
regions = ['Norte', 'Nordeste', 'Sudeste', 'Sul', 'Centro-Oeste']
bands = ['ate_2000', '2000_4000', '4000_8000', '8000_16000', 'mais_16000']
domain = {}
for upa, dom, uc, uf, situ, peso, renda in db.execute('SELECT cod_upa,num_dom,num_uc,uf,situacao,peso_final,renda_centavos FROM unidades_consumo JOIN domicilios USING(cod_upa,num_dom)'):
    faixa = 'ausente' if renda is None else next((b for b, lim in zip(bands, [200000, 400000, 800000, 1600000]) if renda <= lim), bands[-1])
    domain[upa, dom, uc] = {'uf': uf, 'regiao': regions[int(uf[0]) - 1], 'situacao': situ, 'peso': peso, 'faixa': faixa, 'renda': renda}
facts = {}
for table in ('aquisicoes', 'classificacao_incerta'):
    facts[table] = []
    for r in db.execute(f'SELECT a.*,p.descricao AS produto,p.categoria,p.contexto,f.descricao AS forma_desc FROM {table} a JOIN produtos p USING(v9001) JOIN formas_aquisicao f ON f.codigo=a.v9002 ORDER BY id'):
        d = dict(r)
        k = tuple((d[c] for c in ('cod_upa', 'num_dom', 'num_uc')))
        facts[table].append({**d, **domain[k], 'uc': k, 'forma': d['v9002']})
dims = {'indicadores': (None, None), 'categorias': ('categoria', None), 'despesas': ('categoria', None), 'geografia': ('uf', 'uf'), 'comparacoes-regionais': ('regiao', 'regiao'), 'faixas-renda': ('faixa', 'faixa'), 'formas-aquisicao': ('forma', None), 'situacao-domiciliar': ('situacao', 'situacao')}
filter_values = {'uf': '26', 'regiao': 'Nordeste', 'situacao': '2', 'faixa': 'ate_2000', 'categoria': 'Bebidas lácteas', 'forma': 1, 'modulo': 'CADERNETA_COLETIVA'}

def call(path, args=None, expected=200, **kw):
    status, data = req(path, query=urlencode(args or {}), **kw)
    assert status == expected, (path, args, status, data)
    return data

def sub(rows, flt):
    return [r for r in rows if all((r[k] == v for k, v in flt.items()))]

def stats(case, key, group):
    fld, geo = dims[key]
    group_rows = [r for r in sub(facts['aquisicoes'], case) if not fld or r[fld] == group]
    dcase = {k: v for k, v in case.items() if k in ('uf', 'regiao', 'situacao', 'faixa')}
    if geo:
        dcase[geo] = group
    denom = sub(domain.values(), dcase)
    total = sum((r['valor_deflacionado_centavos'] * r['fator_anualizacao'] * r['peso'] / 1200 for r in group_rows))
    return (len(group_rows), len({r['uc'] for r in group_rows}), len(denom), round(total, 2), round(total / sum((r['peso'] for r in denom)), 2))

class Audit(unittest.TestCase):

    @classmethod
    def tearDownClass(cls):
        db.close()

    def test_dimensoes(self):
        casos = [{}, filter_values] + [{k: v} for k, v in filter_values.items()]
        for key in dims:
            for case in casos:
                with self.subTest(key=key, case=case):
                    rows = call('/pof/' + key, case)['dados']
                    expected = Counter((r[dims[key][0]] if dims[key][0] else 'Total' for r in sub(facts['aquisicoes'], case)))
                    self.assertEqual({r['grupo']: r['registros_amostrais'] for r in rows}, dict(expected))
                    for r in rows:
                        n, u, d, t, m = stats(case, key, r['grupo'])
                        self.assertEqual((n, u, d), (r['registros_amostrais'], r['ucs_com_registro'], r['ucs_amostrais_dominio']))
                        self.assertAlmostEqual(t, r['despesa_mensal_expandida_rs'], places=2)
                        self.assertEqual(m, r['despesa_media_mensal_por_uc_rs'])

    def test_paginacao_e_pares(self):
        keys = list(filter_values)
        casos = [{}, filter_values, {k: filter_values[k] for k in keys if k != 'categoria'}] + [{k: filter_values[k] for k in pair} for pair in itertools.combinations(keys, 2)]
        for route, table in [('/pof/aquisicoes', 'aquisicoes'), ('/pof/classificacao-incerta', 'classificacao_incerta')]:
            for case in casos:
                esperado = sub(facts[table], case)
                for off, lim in ((0, 1), (min(10, len(esperado)), 25), (len(esperado), 100)):
                    with self.subTest(table=table, case=case, off=off):
                        resposta = call(route, {**case, 'offset': off, 'limite': lim})
                        self.assertEqual((resposta['total'], resposta['offset'], resposta['limite']), (len(esperado), off, lim))
                        for r, e in zip(resposta['dados'], esperado[off:off + lim], strict=True):
                            for k in ('id', 'modulo', 'v9001', 'produto', 'categoria', 'contexto', 'uf', 'regiao', 'situacao', 'faixa', 'v9002', 'estado_valor_corrente', 'imputado'):
                                self.assertEqual(r[k], e[k])
                            self.assertEqual(r['forma'], e['forma_desc'])
                            for k in ('valor_corrente', 'valor_deflacionado'):
                                self.assertEqual(r[k], None if e[k + '_centavos'] is None else e[k + '_centavos'] / 100)
                            self.assertTrue({'cod_upa', 'num_dom', 'num_uc', 'cod_informante'}.isdisjoint(r))

    def test_invalido_sem_resultado(self):
        for route in ('aquisicoes', 'classificacao-incerta', 'indicadores', 'perfil', 'painel'):
            for k, v in [('uf', 'XX'), ('regiao', 'errado'), ('situacao', '3'), ('faixa', '1'), ('forma', '13'), ('modulo', 'ignorado'), ('categoria', 'x' * 101)]:
                call('/pof/' + route, {k: v}, 422)
            empty = call('/pof/' + route, {'uf': '26', 'regiao': 'Sul'})['dados']
            self.assertFalse(empty if route not in ('perfil', 'painel') else empty['unidades_com_registro'] if route == 'perfil' else empty['indicadores'])
        for route in ('aquisicoes', 'classificacao-incerta'):
            for k, v in [('limite', 0), ('limite', 101), ('offset', -1), ('offset', 2 ** 63)]:
                call('/pof/' + route, {k: v}, 422)
        call('/pof/ignorado', expected=422)
        for route in ('/produtos/', '/ingredientes', '/data/pof_2024_2025/tratados/pof.sqlite3'):
            call(route, expected=404)
        for args in ({'uf': '19'}, {'filtro_digitado_errado': '26'}, {'categoria': 'desconhecida'}):
            call('/pof/aquisicoes', args, 422)

    def test_perfil_painel(self):
        moradores = defaultdict(list)
        for a, b, c, idade in db.execute('SELECT cod_upa,num_dom,num_uc,idade FROM moradores'):
            moradores[a, b, c].append(idade)
        for caso in ({}, filter_values, {'regiao': 'Sul', 'situacao': '1'}):
            chave = {r['uc'] for r in sub(facts['aquisicoes'], caso)}
            p = call('/pof/perfil', caso)['dados']
            self.assertEqual(p['unidades_com_registro'], len(chave))
            self.assertEqual(p['moradores_vinculados_as_ucs'], sum((len(moradores[k]) for k in chave)))
            self.assertEqual(p['ucs_com_menores_identificados'], sum((any((i is not None and i < 18 for i in moradores[k])) for k in chave)))
            self.assertEqual(p['media_amostral_renda_mensal_uc_rs'], round(sum((domain[k]['renda'] for k in chave)) / len(chave) / 100, 2))
            painel = call('/pof/painel', caso)['dados']
            self.assertEqual(painel['perfil'], p)
            for d in dims.keys() - {'despesas'}:
                self.assertEqual(painel[d], call('/pof/' + d, caso)['dados'])

    def test_estado_e_fontes(self):
        self.assertEqual(len(call('/pof/opcoes')['categorias']), 6)
        self.assertEqual(len(call('/pof/metadados')['variaveis']), 67)
        self.assertEqual(len(call('/fontes')['variaveis']), 255)
        freire = call('/preferencias')
        self.assertEqual((freire['registros'], len(freire['tabelas'])), (84, 10))
        self.assertEqual(call('/openapi.json')['info']['version'], '3.0.0')
        for rota in ('/', '/docs', '/redoc', '/static/site.js', '/static/style.css'):
            call(rota, raw=True)
        with TemporaryDirectory() as temp:
            with patch.dict(os.environ, {'BIODESSERT_POF_DB_PATH': temp + '/inexistente'}):
                for rota in ('aquisicoes', 'classificacao-incerta', 'indicadores', 'perfil', 'painel', 'opcoes'):
                    call('/pof/' + rota, expected=503)
            for name, content in [('invalido', b'arquivo sem sqlite'), ('sem esquema', b'')]:
                p = Path(temp) / name
                p.write_bytes(content)
                with patch.dict(os.environ, {'BIODESSERT_POF_DB_PATH': str(p)}):
                    for rota in ('aquisicoes', 'classificacao-incerta', 'indicadores', 'perfil', 'painel', 'opcoes'):
                        call('/pof/' + rota, expected=503)
