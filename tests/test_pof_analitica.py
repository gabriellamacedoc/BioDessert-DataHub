import unittest
from collections import defaultdict
from urllib.parse import urlencode
from unittest.mock import patch

from app.main import criar_app
from app.services import pof
from test_api import requisitar

ROTAS = {
    "resumo-economico", "categorias", "produtos", "monetariedade", "ocorrencia", "geografia",
    "perfil-socioeconomico", "contexto", "qualidade", "precisao", "indicadores",
}


class TestePofAnalitica(unittest.TestCase):
    def consultar(self, rota, **filtros):
        status, dados = requisitar("/pof/analitica/" + rota, query=urlencode(filtros))
        self.assertEqual(status, 200)
        return dados

    def test_reconciliacao_independente_pesos_valores_e_deduplicacao(self):
        for filtros, where in (
            ({}, "1"),
            ({"uf": "26", "situacao": "2", "forma": "1"}, "d.uf='26' AND d.situacao='2'"),
        ):
            with self.subTest(filtros=filtros), pof.conectar() as db:
                dominio = {
                    tuple(linha[:3]): linha[3] for linha in db.execute(
                        "SELECT u.cod_upa,u.num_dom,num_uc,peso_final FROM unidades_consumo u "
                        f"JOIN domicilios d USING(cod_upa,num_dom) WHERE {where}"
                    )
                }
                selecionadas = set()
                somas = defaultdict(float)
                contagem = 0
                for linha in db.execute(
                    "SELECT cod_upa,num_dom,num_uc,v9002,valor_deflacionado_centavos,fator_anualizacao "
                    "FROM aquisicoes"
                ):
                    uc = tuple(linha[:3])
                    forma, valor, fator = linha[3:]
                    if uc not in dominio or ("forma" in filtros and str(forma) != filtros["forma"]):
                        continue
                    contagem += 1
                    selecionadas.add(uc)
                    grupo = "monetario" if forma <= 6 else "nao_monetario" if forma <= 11 else "outras_formas"
                    somas[grupo] += valor / 100 * fator / 12 * dominio[uc]
                peso_dominio = sum(dominio.values())
                peso_selecionadas = sum(dominio[uc] for uc in selecionadas)
                linha, = self.consultar("resumo-economico", **filtros)["dados"]
                self.assertEqual(linha["registros_amostrais"], contagem)
                self.assertEqual(linha["ucs_distintas_com_registro"], len(selecionadas))
                self.assertEqual(linha["ucs_amostrais_dominio"], len(dominio))
                self.assertAlmostEqual(linha["ucs_ponderadas_dominio"], peso_dominio, places=5)
                self.assertAlmostEqual(linha["ucs_ponderadas_com_registro"], peso_selecionadas, places=5)
                self.assertEqual(linha["proporcao_ponderada_ucs_com_registro"],
                                 round(peso_selecionadas / peso_dominio, 8))
                for grupo in ("monetario", "nao_monetario", "outras_formas"):
                    self.assertAlmostEqual(linha[f"valor_{grupo}_mensal_expandido_rs"], somas[grupo], places=2)
                self.assertAlmostEqual(linha["valor_mensal_expandido_rs"], sum(somas.values()), places=2)
                if not filtros:
                    self.assertEqual((contagem, len(selecionadas)), (20130, 13013))
                    legado = requisitar("/pof/indicadores")[1]["dados"][0]
                    self.assertEqual(linha["valor_medio_mensal_aquisicao_por_uc_rs"],
                                     legado["despesa_media_mensal_por_uc_rs"])
                    self.assertEqual(linha["desembolso_medio_mensal_por_uc_rs"], 13.71)

    def test_participacao_produtos_e_recortes(self):
        categorias = self.consultar("categorias")["dados"]
        self.assertAlmostEqual(sum(l["participacao_categoria_no_valor"] for l in categorias), 1, places=7)
        primeira = categorias[0]
        isolada, = self.consultar("categorias", categoria=primeira["grupo"])["dados"]
        self.assertEqual(isolada, primeira)
        produtos = self.consultar("produtos")["dados"]
        self.assertEqual(len(produtos), 74)
        self.assertTrue(all(len(p["grupo"]) == 8 and p["rotulo"] for p in produtos))
        self.assertEqual(self.consultar("produtos", codigo_produto=produtos[0]["grupo"])["dados"], [produtos[0]])
        incerto = self.consultar("resumo-economico", recorte="incerto")
        self.assertEqual(incerto["recorte"], "incerto")
        linha, = incerto["dados"]
        self.assertEqual((linha["registros_amostrais"], linha["ucs_distintas_com_registro"]), (636, 575))
        self.assertEqual(sum(p["registros_amostrais"] for p in produtos), 20130)

    def test_dimensoes_monetariedade_e_dominio(self):
        total, = self.consultar("ocorrencia")["dados"]
        for dimensao, tamanho in (("regiao", 5), ("uf", 27), ("situacao", 2)):
            linhas = self.consultar("geografia", dimensao=dimensao)["dados"]
            self.assertEqual(len(linhas), tamanho)
            self.assertEqual(sum(l["ucs_amostrais_dominio"] for l in linhas), total["ucs_amostrais_dominio"])
        for dimensao in ("contexto", "modulo", "forma"):
            linhas = self.consultar("contexto", dimensao=dimensao)["dados"]
            self.assertEqual(sum(l["registros_amostrais"] for l in linhas), 20130)
            self.assertTrue(all(l["ucs_amostrais_dominio"] == 77292 for l in linhas))
        forma = {x["grupo"]: x for x in self.consultar("monetariedade")["dados"]}
        self.assertEqual(set(forma), {"monetaria", "nao_monetaria", "outra"})
        self.assertEqual(sum(x["registros_amostrais"] for x in forma.values()), 20130)
        self.assertEqual(forma["outra"]["desembolso_medio_mensal_por_uc_rs"], 0)
        selecao, = self.consultar("ocorrencia", contexto="Alimentação fora do domicílio")["dados"]
        self.assertEqual((selecao["registros_amostrais"], selecao["ucs_amostrais_dominio"]), (380, 77292))

    def test_qualidade_renda_e_composicao(self):
        resultado = self.consultar("qualidade")
        conservador, incerto = resultado["recortes"]
        self.assertEqual([conservador["registros"], incerto["registros"]], [20130, 636])
        self.assertEqual([conservador["valores_imputados"], incerto["valores_imputados"]], [252, 11])
        self.assertEqual(resultado["renda_no_dominio"], {
            "ucs_amostrais_dominio": 77292, "ucs_com_renda_ausente": 0,
            "ucs_com_renda_zero": 4, "ucs_com_renda_negativa": 0,
        })
        for recorte in resultado["recortes"]:
            self.assertEqual(recorte["valores_deflacionados_preenchidos"], recorte["registros"])
            self.assertEqual(sum(recorte[f"valores_correntes_{estado}"] for estado in
                                 ("informados", "ausentes", "ignorados")), recorte["registros"])
            for campo in recorte["campos"]:
                self.assertEqual(campo["preenchidos"] + campo["nulos"] + campo["textos_vazios"],
                                 recorte["registros"])
        campos = {c["campo"]: c for c in conservador["campos"]}
        self.assertEqual(campos["ultimo_mes"]["registros_aplicaveis"], 0)
        self.assertEqual(campos["cod_informante"]["registros_aplicaveis"], 380)
        self.assertEqual(campos["subgrupo_ibge"]["textos_vazios"], 380)
        perfil = self.consultar("perfil-socioeconomico")
        dominio, alvo = perfil["composicao_amostral"]
        self.assertEqual((dominio["ucs"], alvo["ucs"]), (77292, 13013))
        self.assertEqual((dominio["moradores_vinculados"], alvo["moradores_vinculados"]), (205289, 37798))
        self.assertEqual(alvo["proporcao_amostral_ucs_com_menores_entre_idades_completas"],
                         round(alvo["ucs_com_idades_completas_e_menores"] / alvo["ucs_com_idades_completas"], 8))

    def test_vazios_dominio_com_registro_raro_e_filtros_invalidos(self):
        zero, = self.consultar("ocorrencia", codigo_produto="00000000", uf="11")["dados"]
        self.assertGreater(zero["ucs_amostrais_dominio"], 0)
        self.assertEqual(zero["proporcao_ponderada_ucs_com_registro"], 0)
        vazio, = self.consultar("ocorrencia", uf="26", regiao="Sul")["dados"]
        self.assertEqual(vazio["ucs_amostrais_dominio"], 0)
        self.assertIsNone(vazio["proporcao_ponderada_ucs_com_registro"])
        self.assertIsNone(vazio["valor_medio_mensal_aquisicao_por_uc_rs"])
        self.assertEqual(self.consultar("produtos", codigo_produto="00000000")["dados"], [])
        pequeno = self.consultar("ocorrencia", dimensao="produto", uf="12", situacao="2")["dados"]
        self.assertTrue(any(l["registros_amostrais"] == 1 for l in pequeno))
        self.assertTrue(all(0 <= l["proporcao_ponderada_ucs_com_registro"] <= 1 for l in pequeno))
        for query in ("recorte=ambos", "codigo_produto=1", "dimensao=idade", "uf=26&uf=27", "extra=1"):
            self.assertEqual(requisitar("/pof/analitica/ocorrencia", query=query)[0], 422)

    def test_catalogo_precisao_swagger_e_controle_publico(self):
        precisao = self.consultar("precisao")
        self.assertEqual(precisao["pesos_replicacao_no_original"], 200)
        self.assertEqual(precisao["status"], "nao_determinada")
        for medida in ("erro_padrao", "coeficiente_de_variacao", "intervalo_de_confianca", "classificacao"):
            self.assertIsNone(precisao[medida])
        catalogo = self.consultar("indicadores")
        self.assertEqual((catalogo["pares_tabela_campo_originais"], catalogo["campos_originais_pof"]), (255, 67))
        fechado = requisitar("/dicionario", query="base=pof")[1]["variaveis"]
        campos = {(v["tabela"], v["nome_tecnico"]) for v in fechado}
        for indicador in catalogo["indicadores_derivados"]:
            self.assertEqual(indicador["nivel_acesso"], "local")
            for fonte in indicador["campos_utilizados"]:
                self.assertTrue({(fonte["tabela"], campo) for campo in fonte["campos"]} <= campos)
        local = requisitar("/openapi.json")[1]["paths"]
        self.assertEqual({r for r in local if r.startswith("/pof/analitica/")},
                         {"/pof/analitica/" + r for r in ROTAS})
        for rota in ROTAS:
            schema = local["/pof/analitica/" + rota]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
            self.assertIn("$ref", schema)
        publico = criar_app("publico")
        with patch.object(pof, "conectar", side_effect=AssertionError("Acesso POF interno")):
            for rota in ROTAS:
                self.assertEqual(requisitar("/pof/analitica/" + rota, aplicacao=publico)[0], 404)
            swagger = requisitar("/openapi.json", aplicacao=publico)[1]
            self.assertFalse(any(r.startswith("/pof/analitica/") for r in swagger["paths"]))
