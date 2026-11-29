"""Contagens lexicais reproduzíveis por avaliação, sem classificação de sentimento."""
import re
import unicodedata

TERMOS = {
    "sabor": r"sabor(?:es)?|sab[oó]roso|gosto|flavou?rs?|tastes?",
    "textura": r"texturas?|textures?",
    "consistencia": r"consistencias?|consistency",
    "cremosidade": r"cremosidade|cremos[oa]s?|creaminess|creamy",
    "dulcor": r"dulcor|docura|doce[s]?|sweet(?:ness)?",
    "acidez": r"acidez|acid[oa]s?|acidity|sour(?:ness)?",
    "aroma": r"aromas?|cheiro[s]?|smell[s]?|scent[s]?",
    "preco": r"precos?|car[oa]s?|barat[oa]s?|prices?|expensive|cheap",
    "embalagem": r"embalage(?:m|ns)|pacote[s]?|packages?|packaging",
    "praticidade": r"praticidade|pratic[oa]s?|convenien(?:t|ce)",
    "ingredientes": r"ingredientes?|ingredients?|composicao",
    "percepcao_de_saude": r"saude|saudave(?:l|is)|healthy|health|probioticos?|probiotics?",
    "experiencia_de_consumo": r"experiencia de consumo|ao comer|ao provar|quando comi|when i ate|after tasting|eating experience",
    "recompra_explicita": r"compraria de novo|vou comprar de novo|nao compraria de novo|nao vou comprar de novo|compraria novamente|vou comprar novamente|nao compraria novamente|buy again|repurchase",
}
PADROES = {k: re.compile(r"\b(?:" + p + r")\b") for k, p in TERMOS.items()}


def _normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return " ".join("".join(x for x in texto if not unicodedata.combining(x)).split())


def analisar(textos):
    preparados = [_normalizar(t) for t in textos]
    total = len(preparados)
    linhas = []
    for aspecto, padrao in PADROES.items():
        contagens = [len(padrao.findall(t)) for t in preparados]
        mencionaram = sum(n > 0 for n in contagens)
        linhas.append({"aspecto": aspecto, "avaliacoes_analisadas": total, "denominador": total,
                       "avaliacoes_com_mencao": mencionaram, "ocorrencias_lexicais": sum(contagens),
                       "frequencia_percentual": round(100 * mencionaram / total, 2) if total else None})
    return linhas
