import sqlite3
import tempfile
import unittest
from collections import Counter
from contextlib import closing
from pathlib import Path

from scripts.continuar_evidencias import (
    ANTERIOR, BANCO_ANTERIOR, carregar_estudos, carregar_pof, leitura,
    ler_manifesto, preservar, revisar_conflitos,
)
from scripts.evidencias_v3.pof import revisar, razao, calcular, numero


class ContinuacaoEvidenciasTest(unittest.TestCase):
    def test_revisao_cobre_mapa_inteiro(self):
        linhas = revisar(Path("scripts/evidencias_v2/mapa_pof.csv"))
        self.assertEqual(Counter(linha["estado"] for linha in linhas),
                         {"confirmada":81,"ambígua":51,"não encontrada":4})
        self.assertTrue(all(linha["decisao"] for linha in linhas))
        for linha in linhas:
            if linha["categoria"] == "creme lácteo":
                self.assertEqual(linha["recorte"], "excluído")
        self.assertEqual(numero(b"0001.250",1,8,3),1.25)
        self.assertEqual(numero(b"00001250",1,8,3),1.25)

    def test_razao_ponderada_e_supressao(self):
        r = {("E","a"):(2,1,1),("E","b"):(12,3,1)}
        media,ep,n = razao(r,{"E":{"a","b"}})
        self.assertEqual((media,ep,n),(3.5,.75,2))
        dados = [("E","a",1,["Brasil"],{"y":2}),("E","b",3,["Brasil"],{"y":4})]
        linha, = calcular(dados,{"E":{"a","b"}},{"y":"g/dia"})
        self.assertIsNone(linha["estimativa"])
        self.assertEqual(linha["n_positivo"],2)

    @unittest.skipUnless((ANTERIOR / BANCO_ANTERIOR).is_file(), "Pacote candidato v2 indisponível")
    def test_importacao_preserva_v2_e_separa_estudos_e_pof(self):
        ler_manifesto(ANTERIOR)
        with closing(leitura(ANTERIOR/BANCO_ANTERIOR)) as origem, closing(sqlite3.connect(":memory:")) as db:
            origem.backup(db)
            db.execute("PRAGMA foreign_keys=ON")
            estudos = carregar_estudos(db)
            self.assertEqual(len(estudos),8)
            self.assertEqual(len(revisar_conflitos(db)),28)
            linha = {"dominio":"Brasil","medida":"iogurtes","unidade":"%","estimativa":3.6,
                     "erro_padrao":.1,"cv_percentual":3,"n_elegivel":46164,"n_positivo":1361,"status":"divulgável"}
            carregar_pof(db,{"consumo":[linha],"aquisicao_caderneta":[]})
            preservar(db,origem)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchall(),[("ok",)])
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])
            self.assertEqual(db.execute("SELECT count(*) FROM respostas_individuais").fetchone(),(0,))
            self.assertEqual(db.execute("""
                SELECT pais,n FROM amostras_estudo WHERE estudo=? ORDER BY pais
            """,(estudos["curti"],)).fetchall(),[("Argentina",298),("Brasil",100)])
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO estimativas_pof SELECT * FROM estimativas_pof")
