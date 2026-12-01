"""Produz uma única tabela nacional. Mantém a consulta local fora da publicação."""
from decimal import Decimal, ROUND_HALF_UP

MIN_DOMICILIOS = 100
MAX_PARTICIPACAO = 0.10


def arredondar(valor, unidade):
    passo = Decimal(str(unidade))
    resultado = (Decimal(str(valor)) / passo).quantize(Decimal(1), rounding=ROUND_HALF_UP) * passo
    return int(resultado) if isinstance(unidade, int) else float(resultado)


def gerar(db):
    peso = db.execute("""
        SELECT sum(d.peso_final) FROM unidades_consumo u
        JOIN domicilios d USING (cod_upa, num_dom)
    """).fetchone()[0]
    dados = []
    for categoria, domicilios, registros, max_registros, despesa, max_despesa in db.execute("""
        WITH por_domicilio AS (
            SELECT p.categoria, a.cod_upa, a.num_dom, count(*) AS eventos,
                   sum(a.valor_deflacionado_centavos * a.fator_anualizacao * d.peso_final / 1200.0) AS valor
            FROM aquisicoes a JOIN produtos p USING (v9001)
            JOIN domicilios d USING (cod_upa,num_dom)
            GROUP BY p.categoria,a.cod_upa,a.num_dom
        )
        SELECT categoria,count(*),sum(eventos),max(eventos),sum(valor),max(valor)
        FROM por_domicilio GROUP BY categoria ORDER BY categoria
    """):
        if (domicilios >= MIN_DOMICILIOS and max_registros / registros <= MAX_PARTICIPACAO
                and max_despesa / despesa <= MAX_PARTICIPACAO):
            dados.append({"categoria": categoria, "registros_amostrais_aproximados": arredondar(registros, 10),
                          "despesa_media_mensal_por_uc_rs_aproximada": arredondar(despesa / peso, 0.1)})
    return {"revisao": "2026-11-30", "categorias": dados}
