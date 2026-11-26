import csv
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from openpyxl import Workbook

from app.database import RAIZ
from app.services.evidencias import BANCO, DOI, FONTE, SECOES
from scripts.snapshots import calcular_sha256

SAIDA = RAIZ / "data/processed/evidencias/freire_2026"
CONFERIDO = "Conferido no PDF"
APROXIMADO = "Aproximado"
CONFLITANTE = "Conflitante"
INDISPONIVEL = "Indisponível"
ESTUDO = {
    "id": 1, "doi": DOI, "fonte": FONTE,
    "titulo": "Understanding consumer perceptions to guide the design of functional yogurts: Evidence from a Brazilian online survey",
    "autores": "Freire et al.", "ano": 2026, "revista": "Food Research International",
    "referencia": "Freire et al. Food Research International, 223, parte 1, 117874, 2026.",
    "amostra": 177, "respostas_iniciais": 196, "excluidas": 19, "perguntas": 12,
    "periodo": "Outubro de 2024 a janeiro de 2025",
    "metodologia": "Questionário online, amostragem não probabilística por bola de neve, análise textual com IRaMuTeQ e análise de correspondência.",
    "palavras_distintas": 140, "ocorrencias": 870,
    "status_validacao": CONFERIDO,
    "observacoes": "Métodos, pp. 2–4. Dezenove exclusões calculadas pela diferença entre 196 respostas iniciais e 177 válidas. Corpus descrito na seção 3.2, p. 4.",
    "microdados": "Dados mediante solicitação, conforme Data availability, p. 11. Microdados ausentes no material recebido.",
    "reutilizacao": "Licença de reutilização dos microdados não confirmada. Confira as condições antes de redistribuir.",
    "apendices": "A (pp. 2 e 11), B (p. 4) e C (p. 4) citados no artigo. Arquivos suplementares ausentes no material recebido.",
}
NUMERICOS = {
    "id": "INTEGER", "id_estudo": "INTEGER", "ano": "INTEGER", "amostra": "INTEGER",
    "respostas_iniciais": "INTEGER", "excluidas": "INTEGER", "perguntas": "INTEGER",
    "palavras_distintas": "INTEGER", "ocorrencias": "INTEGER", "frequencia_absoluta": "INTEGER",
    "frequencia_aproximada": "INTEGER", "incerteza_aproximada": "INTEGER",
    "percentual": "REAL", "denominador": "INTEGER", "pagina": "INTEGER",
}


def registro(categoria, variavel, *, frequencia=None, percentual=None, unidade=None,
             pagina=None, origem=None, descricao=None, nota=None, aproximada=None,
             incerteza=None, status=CONFERIDO, metodo="Conferência direta no PDF",
             denominador=None):
    return {
        "id_estudo": 1, "categoria": categoria, "variavel": variavel, "descricao": descricao,
        "frequencia_absoluta": frequencia, "percentual": percentual, "unidade": unidade,
        "denominador": denominador, "pagina": pagina, "tabela_figura": origem,
        "metodo_extracao": metodo, "status_validacao": status,
        "observacoes": nota, "doi": DOI, "fonte": FONTE,
        "frequencia_aproximada": aproximada, "incerteza_aproximada": incerteza,
    }


DEMOGRAFIA = (
    ("Gênero", "A", 100.0, (("Feminino", 137, 77.8), ("Masculino", 39, 22.2))),
    ("Estado civil", "B", 99.9, (("Solteiro", 99, 56.2), ("Casado", 65, 36.9), ("Divorciado", 12, 6.8))),
    ("Faixa etária", "C", 100.3, (
        ("18–25 anos", 64, 36.5), ("26–35 anos", 38, 21.6), ("36–45 anos", 42, 24),
        ("46–55 anos", 20, 11.4), ("Acima de 55 anos", 12, 6.8),
    )),
    ("Região", "D", 99.7, (
        ("Sudeste", 133, 75.4), ("Nordeste", 14, 7.9), ("Norte", 13, 7.4),
        ("Sul", 11, 6.2), ("Centro-Oeste", 5, 2.8),
    )),
    ("Escolaridade", "E", 99.8, (
        ("Pós-graduação completa", 74, 42.1), ("Graduação completa", 49, 27.6),
        ("Graduação incompleta", 25, 14.2), ("Pós-graduação incompleta", 18, 10.2),
        ("Ensino médio", 6, 3.4), ("Ensino fundamental", 4, 2.3),
    )),
)
HABITOS = (
    ("Mais de três vezes por semana", 107, 31, 17.4),
    ("Até três vezes por semana", 38, 38, 21.3),
    ("Ocasionalmente", 32, 107, 60.1),
)
CLASSES = (
    ("Microbiota e intestino", 16.1, 4, "Flora intestinal, regulação, probióticos, proteína",
     "Associa iogurte ao funcionamento intestinal e à digestão, com atenção ao sabor e à textura.",
     "Apoio digestivo e equilíbrio da microbiota.", "Consistência agradável e ingredientes funcionais.",
     "Bem-estar intestinal e interesse em imunidade.", "Investigar fibras, vitaminas e culturas com evidência adequada."),
    ("Segurança e praticidade", 12.9, 5, "Segurança, conveniência, doçura, cremosidade",
     "Valoriza um produto confiável, familiar e fácil de consumir.",
     "Acesso econômico e facilidade de uso.", "Doçura familiar e textura cremosa.",
     "Conveniência e confiança no alimento.", "Testar embalagens práticas e formulações de sabor familiar com preço acessível."),
    ("Equilíbrio e digestão", 9.7, 5, "Homogeneidade, equilíbrio, digestão, probiótico",
     "Procura conciliar nutrição, segurança e prazer sensorial e pode investir em qualidade.",
     "Equilíbrio nutricional e apoio digestivo.", "Textura homogênea e cremosa.",
     "Bem-estar digestivo e percepção de qualidade.", "Testar formulação equilibrada e cremosidade com controle de qualidade."),
    ("Nutrição e energia", 12.9, 5, "Nutrição, energia, saciedade, digestão",
     "Procura densidade nutricional, ingredientes naturais e funcionalidade.",
     "Energia, saciedade e conforto digestivo.", "Ingredientes naturais e interesse por probióticos.",
     "Nutrição e suporte às atividades do dia.", "Avaliar composição nutricional e comunicação das características comprovadas."),
    ("Peso e qualidade", 9.7, 5, "Peso, qualidade, digestão, naturalidade",
     "Relaciona escolhas alimentares à qualidade, ao peso e à digestão.",
     "Qualidade e adequação à rotina alimentar.", "Naturalidade e consistência homogênea.",
     "Preocupação com peso e bem-estar digestivo.", "Explorar ingredientes naturais e atributos de qualidade verificáveis."),
    ("Consistência e sabor", 12.9, 5, "Consistência, fruta, sabor, proteína",
     "Considera o valor nutricional junto da experiência sensorial e do custo.",
     "Equilíbrio entre qualidade sensorial e nutricional.", "Sabor perceptível e consistência agradável.",
     "Prazer ao consumir e percepção de valor.", "Testar textura e sabor junto do perfil proteico e nutricional."),
    ("Açúcar e dietas específicas", 12.9, 5, "Açúcar, lactobacilos, cremosidade, atividade física",
     "Observa açúcar, sabor e preço ao escolher opções para sua dieta.",
     "Adequação alimentar e manutenção do apelo sensorial.", "Opções com menos açúcar e boa textura.",
     "Interesses em atividade física, digestão e custo.", "Testar versões com redução de açúcar sem perder apelo sensorial."),
    ("Facilidade e praticidade", 12.9, 5, "Facilidade, versatilidade, nutrientes, energia",
     "Procura um alimento que caiba em uma rotina ativa.",
     "Consumo fácil e aporte nutricional.", "Produtos versáteis, simples de transportar e consumir.",
     "Conveniência, energia e qualidade nutricional.", "Avaliar porções individuais e embalagem para consumo fora de casa."),
)


def estimativa(categoria, nome, valor, figura, *, pagina=8, incerteza=2, nota=None, status=APROXIMADO):
    return registro(categoria, nome, aproximada=valor, incerteza=incerteza, unidade="menções" if pagina == 8 else "participantes",
                    pagina=pagina, origem=figura, status=status, nota=nota,
                    metodo="Interpolação visual no eixo linear, arredondada à unidade. Margem de leitura, sem significado estatístico.")


def dados():
    demografia = [
        registro(categoria, nome, frequencia=n, percentual=pct, unidade="participantes", pagina=9,
                 origem=f"Seção 3.5. Figura 6{painel}, p. 10.",
                 status=CONFLITANTE if painel == "E" else CONFERIDO,
                 nota=f"Total publicado: 176 frequências e {soma:g}% neste conjunto. Denominador não declarado."
                      + (" As barras da Figura 6E divergem do texto." if painel == "E" else ""))
        for categoria, painel, soma, linhas in DEMOGRAFIA for nome, n, pct in linhas
    ]
    demografia += [
        estimativa("Escolaridade", nome, valor, "Figura 6E", pagina=10, status=CONFLITANTE,
                   nota="Estimativa visual. A figura diverge do texto da p. 9.")
        for (nome, _, _), valor in zip(DEMOGRAFIA[-1][3], (67, 27, 52, 13, 15, 2), strict=True)
    ]
    classes = [
        {
            **registro(f"Classe {i}", tema, percentual=pct, unidade="% do corpus textual", pagina=pagina,
                       origem="Seção 3.2. Tabela 1, pp. 6–7.", descricao=descricao,
                       metodo="Síntese em redação própria e conferência do percentual no PDF"),
            "termos_associados": termos, "necessidades": necessidades, "preferencias": preferencias,
            "motivacoes": motivacoes, "implicacoes_produto": implicacoes,
        }
        for i, (tema, pct, pagina, termos, descricao, necessidades, preferencias, motivacoes, implicacoes)
        in enumerate(CLASSES, 1)
    ]
    secoes = {
        "demografia": demografia,
        "sabores": [
            registro("Sabores", nome, frequencia=n, unidade="menções", pagina=7, origem="Tabela 2")
            for nome, n in (
                ("Morango", 50), ("Frutas vermelhas", 42), ("Baunilha", 13), ("Natural", 12),
                ("Maracujá", 10), ("Coco", 9), ("Abacaxi", 6), ("Pistache", 5), ("Amora", 5), ("Mel", 5),
            )
        ],
        "ingredientes-funcionais": [
            registro("Ingredientes funcionais", nome, frequencia=n, unidade="menções",
                     pagina=7, origem="Seção 3.3. Figura 4A, p. 8.")
            for nome, n in (("Probióticos", 75), ("Compostos bioativos", 49), ("Vitaminas e minerais", 25))
        ] + [
            estimativa("Ingredientes funcionais", nome, n, "Figura 4A")
            for nome, n in (("Prebióticos", 16), ("Ácidos graxos", 11))
        ],
        "motivacoes": [
            registro("Motivações", "Saúde intestinal", aproximada=90, unidade="menções", pagina=7,
                     origem="Seção 3.3. Figura 4B, p. 8.", status=APROXIMADO,
                     metodo="Aproximação no próprio texto do artigo",
                     nota="Os autores informam quase 90 menções, sem publicar contagem exata no texto."),
        ] + [
            estimativa("Motivações", nome, n, "Figura 4B")
            for nome, n in (("Digestão", 18), ("Imunidade", 19), ("Controle de peso", 23),
                            ("Energia", 11), ("Praticidade", 8))
        ] + [
            registro("Motivações", nome, pagina=3, origem="Seção 2.3.2", status=INDISPONIVEL,
                     nota="Opção do questionário sem frequência publicada na Figura 4B.")
            for nome in ("Saúde do coração", "Redução de inflamação", "Outros motivos")
        ],
        "barreiras": [
            estimativa("Barreiras", nome, n, "Figura 4C", nota=nota)
            for nome, n, nota in (
                ("Preço", 71, "Identificado como principal barreira no texto da p. 7."),
                ("Sabor", 36, None), ("Disponibilidade", 25, None),
                ("Intolerância ou alergia a lácteos", 19, None), ("Descrença nos benefícios", 8, None),
            )
        ] + [
            registro("Barreiras", "Outras barreiras", pagina=3, origem="Seção 2.3.2", status=INDISPONIVEL,
                     nota="Opção do questionário sem frequência publicada na Figura 4C.")
        ],
        "classes-tematicas": classes,
        "habitos": [
            registro("Frequência de consumo", nome, frequencia=n, percentual=pct, unidade="participantes",
                     pagina=pagina, origem=origem, status=CONFLITANTE,
                     denominador=177 if pagina == 2 else None,
                     nota=f"{nota} Divergência entre páginas pendente de esclarecimento pelos autores.")
            for pagina, origem, nota, linhas in (
                (2, "Seção 2.1", "As frequências somam 177. Percentuais não publicados neste trecho.",
                 [(nome, antes, None) for nome, antes, _, _ in HABITOS]),
                (9, "Seção 3.5. Figura 6F, p. 10.", "As frequências somam 176 e os percentuais 98,8%.",
                 [(nome, depois, pct) for nome, _, depois, pct in HABITOS]),
            )
            for nome, n, pct in linhas
        ],
        "limitacoes": [
            registro("Limitação", nome, pagina=pagina, origem=origem, descricao=descricao, status=status)
            for nome, pagina, origem, descricao, status in (
                ("Amostragem", 9, "Seção 3.6", "Amostra por bola de neve, sem representatividade nacional.", CONFERIDO),
                ("Composição", 9, "Seções 3.5 e 3.6", "Predominância do Sudeste e de participantes do gênero feminino.", CONFERIDO),
                ("Denominadores e percentuais", 9, "Seção 3.5", "Os totais demográficos somam 176 em cada dimensão para amostra analítica de 177. Os denominadores não foram declarados e as somas percentuais foram preservadas.", CONFLITANTE),
                ("Escolaridade", 10, "Figura 6E e seção 3.5, p. 9", "A figura de escolaridade diverge do texto. As duas versões estão identificadas na demografia.", CONFLITANTE),
                ("Frequência de consumo", 9, "Seções 2.1 e 3.5", "Contagens distintas nas páginas 2 e 9. Esclarecimento pendente com os autores.", CONFLITANTE),
                ("Microdados", 11, "Data availability", ESTUDO["microdados"], CONFERIDO),
                ("Reutilização", 11, "Data availability", ESTUDO["reutilizacao"], INDISPONIVEL),
                ("Apêndices", 11, "Supplementary data; menções nas pp. 2 e 4", ESTUDO["apendices"], INDISPONIVEL),
            )
        ],
        "qualitativas": [
            registro("Síntese", nome, pagina=pagina, origem=origem, descricao=descricao)
            for nome, pagina, origem, descricao in (
                ("Motivação", 7, "Seção 3.3", "Entre os motivos reportados, destaca-se a saúde intestinal."),
                ("Ingredientes", 7, "Seção 3.3", "Probióticos e bioativos tiveram as maiores contagens de menções entre os aditivos."),
                ("Barreiras", 9, "Conclusão", "Custo e sabor foram apontados como obstáculos ao consumo."),
                ("Análise textual", 4, "Seção 3.2", "A análise distinguiu oito classes do corpus."),
            )
        ],
    }
    return {"estudos_cientificos": [ESTUDO], **{
        SECOES[secao]: [{"id": i, **linha} for i, linha in enumerate(linhas, 1)]
        for secao, linhas in secoes.items()
    }}


def gerar():
    tabelas = dados()
    SAIDA.mkdir(parents=True, exist_ok=True)
    planilha = Workbook()
    planilha.remove(planilha.active)
    with tempfile.NamedTemporaryFile(dir=BANCO.parent, suffix=".tmp", delete=False) as arquivo:
        temporario = Path(arquivo.name)
    with closing(sqlite3.connect(temporario)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        for tabela, linhas in tabelas.items():
            campos = list(linhas[0])
            colunas = [
                f"{c} {NUMERICOS.get(c, 'TEXT')}"
                + (" PRIMARY KEY" if c == "id" else "")
                + (" NOT NULL REFERENCES estudos_cientificos(id)" if c == "id_estudo" else "")
                for c in campos
            ]
            db.execute(f"CREATE TABLE {tabela} ({', '.join(colunas)})")
            db.executemany(
                f"INSERT INTO {tabela} VALUES ({','.join('?' for _ in campos)})",
                [tuple(linha.values()) for linha in linhas],
            )
            with (SAIDA / f"{tabela}.csv").open("w", encoding="utf-8-sig", newline="") as arquivo:
                csv_out = csv.DictWriter(arquivo, fieldnames=campos)
                csv_out.writeheader()
                csv_out.writerows(linhas)
            aba = planilha.create_sheet(tabela[:31])
            aba.append(campos)
            for linha in linhas:
                aba.append(list(linha.values()))
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
    temporario.replace(BANCO)
    planilha.save(SAIDA / "freire_2026.xlsx")
    (SAIDA / "freire_2026.json").write_text(json.dumps(tabelas, ensure_ascii=False, indent=2), encoding="utf-8")
    (SAIDA / "manifesto.json").write_text(json.dumps({
        "doi": DOI, "referencia": ESTUDO["referencia"], "data_extracao": "2026-11-26",
        "metodologia": ESTUDO["metodologia"], "status_validacao": CONFERIDO,
        "registros_por_tabela": {k: len(v) for k, v in tabelas.items()},
        "proveniencia": "Artigo integral, com localização, método e status no nível do registro.",
        "apendices": ESTUDO["apendices"],
        "sha256_pdf_consultado": "e0d4569bcc9b00aebd55f56b6990a294c50b013c8070caa119d0d01df2703205",
        "limitacoes": tabelas["limitacoes_estudos"], "microdados": ESTUDO["microdados"],
        "reutilizacao": ESTUDO["reutilizacao"],
        "sha256": {f.name: calcular_sha256(f) for f in sorted(SAIDA.iterdir()) if f.name != "manifesto.json"},
        "sha256_sqlite": calcular_sha256(BANCO),
    }, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    gerar()
