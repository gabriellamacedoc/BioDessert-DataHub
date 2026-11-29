"""Estimativas da POF a partir de arquivos públicos de largura fixa."""

import csv
import math
from collections import Counter, defaultdict
from zipfile import ZipFile

MAPA_CONSUMO = "consumo pessoal"
MAPA_AQUISICAO = "aquisição/despesa"
TAMANHO_ZIP_OFICIAL = 146294013
IOGURTES_IBGE = frozenset(("7901201", "7901203", "7901204", "7903901", "7904001"))


def revisar(mapa):
    with mapa.open(encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))
    for linha in linhas:
        d = linha["descricao_oficial"]
        estado = linha["estado"]
        if estado == "não encontrada":
            recorte, motivo = "sem código", "Sem categoria oficial específica no mapa."
        elif estado == "confirmada":
            recorte = "principal"
            motivo = "Produto explicitamente lácteo conforme a descrição deste cadastro. Diet/light não implica funcionalidade."
        elif linha["categoria"] == "creme lácteo":
            recorte, motivo = "excluído", "Creme de leite é ingrediente; código não indica sobremesa."
        elif "GELEIA" in d:
            recorte, motivo = "excluído", "Cadastro classifica a mousse como geleia."
        elif " EM PO" in d or d.startswith(("PO ", "MISTURA ")):
            recorte, motivo = "excluído", "Pó ou mistura não prova aquisição de sobremesa pronta."
        elif any(x in d for x in ("FUBA","LARANJA"," DE PAO"," DE SORVETE"," INFANTIL")):
            recorte, motivo = "excluído", "Preparação ou público distinto; matriz láctea não demonstrada."
        elif d in ("PUDIM", "PUDIM DIET") and linha["codigo"].startswith("24"):
            recorte, motivo = "complementar", "Sobremesa genérica da despesa fora do domicílio; não pertence à caderneta."
        else:
            recorte, motivo = "complementar", f"{linha['categoria'].capitalize()} com matriz ou apresentação não identificada na descrição."
        linha["recorte"] = recorte
        linha["decisao"] = motivo
    return linhas


def numero(linha, inicio, fim, casas=0):
    campo = linha[inicio - 1:fim].strip()
    return (float(campo) if b"." in campo else int(campo) / 10**casas) if campo else None


def leia(zipfile, nome):
    membro, = [f for f in zipfile.namelist() if f.rsplit("/", 1)[-1].upper() == nome + ".TXT"]
    return zipfile.open(membro)


def grupo_regiao(uf):
    return {"1":"Norte","2":"Nordeste","3":"Sudeste","4":"Sul","5":"Centro-Oeste"}[uf[:1]]


def dominios(uf, idade=None, sexo=None, renda=None, escolaridade=None):
    yield "Brasil"
    yield grupo_regiao(uf)
    if uf == "26":
        yield "Pernambuco"
    if idade is not None:
        yield "idade " + ("10–19" if idade<20 else "20–39" if idade<40 else "40–59" if idade<60 else "60+")
    if sexo in (b"1",b"2"):
        yield "sexo " + ("homens" if sexo==b"1" else "mulheres")
    if renda is not None:
        yield "renda familiar disponível per capita " + ("até R$ 500" if renda<=500 else "R$ 501–1.000" if renda<=1000 else "R$ 1.001–2.000" if renda<=2000 else "acima de R$ 2.000")
    if escolaridade and escolaridade != b" ":
        yield "nível de instrução IBGE " + escolaridade.decode("ascii")


def razao(partes, desenho):
    """Razão ponderada com linearização de Taylor por estrato/UPA (com reposição)."""
    denominador = sum(w for _, w, _ in partes.values())
    n = sum(n for _, _, n in partes.values())
    if not denominador:
        return None, None, n
    media = sum(y for y, _, _ in partes.values()) / denominador
    variancia = 0.0
    for estrato, upas in desenho.items():
        m = len(upas)
        if m < 2:
            return media, None, n
        residuos = []
        for upa in upas:
            y,w,_ = partes.get((estrato, upa), (0,0,0))
            residuos.append(y - media*w)
        centro = sum(residuos)/m
        variancia += m/(m-1) * sum((v-centro)**2 for v in residuos)
    return media, math.sqrt(variancia)/denominador, n


def calcular(unidades, desenho, medidas):
    denominadores = defaultdict(dict)
    numeradores = defaultdict(lambda: defaultdict(float))
    positivos = Counter()
    for estrato, upa, peso, grupos, valores in unidades:
        psu = (estrato, upa)
        for dominio in grupos:
            w,n = denominadores[dominio].get(psu, (0,0))
            denominadores[dominio][psu] = (w+peso,n+1)
            for medida, valor in valores.items():
                numeradores[dominio,medida][psu] += peso*valor
                positivos[dominio,medida] += valor>0
    linhas = []
    for dominio, psus in sorted(denominadores.items()):
        for medida, unidade in medidas.items():
            numerador = numeradores[dominio,medida]
            partes = {k:(numerador.get(k,0),w,n) for k,(w,n) in psus.items()}
            media,ep,n = razao(partes,desenho)
            n_pos = positivos[dominio,medida]
            cv = ep/media*100 if ep is not None and media else None
            publicavel = n_pos >= 30 and cv is not None and cv <= 30
            linhas.append({"dominio":dominio,"medida":medida,"unidade":unidade,
                           "estimativa":media if publicavel else None,"erro_padrao":ep if publicavel else None,
                           "cv_percentual":cv if publicavel else None,"n_elegivel":n,"n_positivo":n_pos,
                           "status":"divulgável" if publicavel else "suprimido (precisão)"})
    return linhas


def analisar(arquivo, mapa):
    if arquivo.stat().st_size != TAMANHO_ZIP_OFICIAL:
        raise ValueError("Tamanho do ZIP diverge da edição oficial; verifique o download")
    selecao = {(r["modulo"],r["codigo"]):r for r in mapa if r["codigo"] and r["recorte"] in ("principal","complementar")}
    with ZipFile(arquivo) as z:
        with leia(z,"MORADOR") as f:
            moradores = {l[7:21]:(numero(l,33,35),l[35:36],numero(l,117,136,10),l[115:116]) for l in f}
        quadro = Counter()
        dias = defaultdict(dict)
        pesos = {}
        with leia(z,"CONSUMO_ALIMENTAR") as f:
            for linha in f:
                chave = linha[7:21]
                etapa = linha[21:23]
                quadro[etapa.decode("ascii")] += 1
                codigo = linha[31:38].decode("ascii")
                valores = dias[chave].setdefault(etapa, Counter())
                pesos[chave] = (linha[2:6], linha[7:16], numero(linha,504,518,8), linha[:2].decode("ascii"))
                valor = numero(linha,69,77,3)
                if valor is None:
                    continue
                item = selecao.get((MAPA_CONSUMO,codigo))
                if codigo in IOGURTES_IBGE:
                    valores["iogurtes g/dia"] += valor
                if item and item["categoria"] != "iogurte":
                    if item["recorte"] == "principal":
                        valores["sobremesas principal g/dia"] += valor
                    valores["sobremesas principal + complementar g/dia"] += valor
        primeiro = b"72"
        desenho = defaultdict(set)
        unidades = []
        for chave, registros in dias.items():
            if primeiro not in registros:
                continue
            estrato,upa,peso,uf = pesos[chave]
            idade,sexo,renda,escolaridade = moradores[chave]
            valores = registros[primeiro]
            valores["iogurtes frequência %"] = 100 if valores["iogurtes g/dia"]>0 else 0
            desenho[estrato].add(upa)
            unidades.append((estrato,upa,peso,list(dominios(uf,idade,sexo,renda,escolaridade)),valores))
        consumo = calcular(unidades, desenho, {
            "iogurtes g/dia":"g por pessoa/dia","iogurtes frequência %":"%",
            "sobremesas principal g/dia":"g por pessoa/dia",
            "sobremesas principal + complementar g/dia":"g por pessoa/dia",
        })
        referencias = {"iogurtes frequência %":3.6,"iogurtes g/dia":8.1}
        confronto = [{"medida":r["medida"],"calculada":r["estimativa"],"oficial":referencias[r["medida"]],
                      "reproduzida":round(r["estimativa"],1)==referencias[r["medida"]]}
                     for r in consumo if r["dominio"]=="Brasil" and r["medida"] in referencias]
        if len(confronto) != len(referencias) or not any(r["reproduzida"] for r in confronto) or len(unidades)!=46164:
            raise ValueError(f"Referência IBGE não reproduzida: {confronto}; n={len(unidades)}; quadros={quadro}")
        with leia(z,"DOMICILIO") as f:
            domicilios = {l[7:18]:(l[2:6],l[7:16],numero(l,65,78,8),l[:2].decode("ascii")) for l in f}
        desenho = defaultdict(set)
        cotacoes = defaultdict(Counter)
        with leia(z,"CADERNETA_COLETIVA") as f:
            for l in f:
                codigo = l[24:31].decode("ascii")
                item = selecao.get((MAPA_AQUISICAO,codigo))
                if not item:
                    continue
                valor = numero(l,56,65,2)
                if valor is None:
                    continue
                dados = cotacoes[l[7:18]]
                if item["categoria"]=="iogurte":
                    dados["iogurtes valor deflacionado"] += valor
                else:
                    if item["recorte"]=="principal":
                        dados["sobremesas principal valor deflacionado"] += valor
                    dados["sobremesas principal + complementar valor deflacionado"] += valor
        unidades_dom = []
        for chave,(estrato,upa,peso,uf) in domicilios.items():
            desenho[estrato].add(upa)
            unidades_dom.append((estrato,upa,peso,list(dominios(uf)),cotacoes.get(chave,{})))
        unidade = "BRL por domicílio no período da caderneta"
        aquisicao = calcular(unidades_dom,desenho,{m:unidade for m in (
            "iogurtes valor deflacionado", "sobremesas principal valor deflacionado",
            "sobremesas principal + complementar valor deflacionado",
        )})
    return {"controle_oficial_tabela_2":confronto,"quadros_consumo":quadro,
            "pessoas_primeiro_recordatorio":len(unidades),"domicilios":len(domicilios),
            "consumo":consumo,"aquisicao_caderneta":aquisicao}
