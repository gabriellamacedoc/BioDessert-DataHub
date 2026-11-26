
import argparse
import requests
import hashlib
import json
import time

from pathlib import Path
from datetime import datetime, timezone

from scripts.snapshots import criar_pasta_snapshot, finalizar_snapshot, salvar_json


# ==========================================
# 1. CONFIGURAÇÕES
# ==========================================

RAIZ = Path(__file__).resolve().parent.parent

PASTA_RAW = RAIZ / "data" / "raw"

parser = argparse.ArgumentParser(description="Coleta produtos em um novo snapshot.")
parser.add_argument("--anterior", type=Path, default=PASTA_RAW / "base_ampliada_v2.json")
parser.add_argument("--saida", type=Path, default=PASTA_RAW / "snapshots")
parser.add_argument("--versao", default="v2.1")
args = parser.parse_args()

ARQUIVO_ANTERIOR = args.anterior

URL = "https://world.openfoodfacts.org/api/v2/search"

META_PRODUTOS = 300

PRODUTOS_POR_PAGINA = 50

MAX_PAGINAS = 5

INTERVALO = 10

MAX_TENTATIVAS = 3

HEADERS = {
    "User-Agent": "BioDessertDataHub/2.1 (academic research)"
}

CATEGORIAS = [
    "en:yogurts",
    "en:dairy-desserts",
    "en:fermented-milk-products",
    "en:fermented-milks",
    "en:probiotic-yogurts",
    "en:kefir",
    "en:milk-puddings",
    "en:flavored-yogurts",
    "en:greek-yogurts",
    "en:drinking-yogurts",
    "en:plain-yogurts",
    "en:dessert-creams",
    "en:chocolate-desserts",
    "en:flans"
]

CAMPOS = (
    "code,product_name,product_name_pt,"
    "generic_name,brands,"
    "categories,categories_tags,"
    "ingredients_text,ingredients_text_pt,"
    "ingredients,ingredients_tags,"
    "ingredients_analysis_tags,"
    "allergens,allergens_tags,traces,"
    "nutriments,labels,labels_tags,"
    "quantity,serving_size,packaging,"
    "packaging_tags,countries,stores,"
    "purchase_places,origins,"
    "additives_tags,nutriscore_grade,"
    "nova_group,flavors,lang,"
    "image_front_url,image_nutrition_url,"
    "image_ingredients_url,"
    "selected_images,last_modified_t"
)


# ==========================================
# 2. RECUPERAR A BASE ANTERIOR
# ==========================================

produtos = {}
consultas = []
falhas = []

if not ARQUIVO_ANTERIOR.exists():

    raise SystemExit(
        "Arquivo da coleta anterior não encontrado."
    )

conteudo_anterior = ARQUIVO_ANTERIOR.read_bytes()
base_anterior = json.loads(conteudo_anterior)
pasta_snapshot = criar_pasta_snapshot(args.saida, args.versao)
sha256_anterior = hashlib.sha256(conteudo_anterior).hexdigest()

consultas = base_anterior.get("consultas", [])


def adicionar_produto(produto, categoria=None):

    codigo = str(produto.get("code") or "").strip()

    if not codigo:
        return

    if codigo not in produtos:

        produtos[codigo] = dict(produto)

        produtos[codigo]["categorias_coleta"] = list(produto.get("categorias_coleta") or [])

    else:

        existente = produtos[codigo]

        # Completar campos ausentes sem apagar
        # informações recuperadas anteriormente.

        for campo, valor in produto.items():

            if campo == "categorias_coleta":
                continue

            if campo not in existente or existente[campo] in (
                None, "", [], {}
            ):

                existente[campo] = valor

    categorias = produtos[codigo]["categorias_coleta"]

    if categoria is not None and categoria not in categorias:
        categorias.append(categoria)


if "produtos" in base_anterior or "products" in base_anterior:
    for produto in base_anterior.get("produtos", base_anterior.get("products", [])):
        adicionar_produto(produto)
else:
    for consulta in consultas:
        for produto in consulta["dados"].get("products", []):
            adicionar_produto(produto, consulta["categoria"])


TOTAL_INICIAL = len(produtos)

print("\n====================================")
print("BIODESSERT DATAHUB - COLETA V2")
print("====================================")

print("Produtos preservados:", TOTAL_INICIAL)
print("Meta de produtos:", META_PRODUTOS)


# ==========================================
# 3. CONSULTA COM NOVAS TENTATIVAS
# ==========================================

sessao = requests.Session()

sessao.headers.update(HEADERS)


def consultar(categoria, pagina):

    parametros = {
        "categories_tags": categoria,
        "countries_tags": "en:brazil",
        "page_size": PRODUTOS_POR_PAGINA,
        "page": pagina,
        "fields": CAMPOS
    }

    for tentativa in range(1, MAX_TENTATIVAS + 1):

        try:

            resposta = sessao.get(
                URL,
                params=parametros,
                timeout=90
            )

            resposta.raise_for_status()

            return resposta.json()

        except (requests.RequestException, ValueError) as erro:

            print(
                f"Tentativa {tentativa}: {erro}"
            )

            status = None

            if isinstance(
                erro, requests.HTTPError
            ) and erro.response is not None:

                status = erro.response.status_code

            if status in [400, 401, 403, 404]:
                break

            if tentativa < MAX_TENTATIVAS:

                espera = 30 * tentativa

                print(
                    f"Aguardando {espera} segundos..."
                )

                time.sleep(espera)

    falhas.append({
        "categoria": categoria,
        "pagina": pagina,
        "situacao": "Consulta não concluída"
    })

    return None


# ==========================================
# 4. SALVAR PROGRESSO
# ==========================================

def salvar_progresso():

    resultado = {
        "data_extracao": datetime.now(
            timezone.utc
        ).isoformat(),

        "total_inicial": TOTAL_INICIAL,

        "total_atual": len(produtos),

        "consultas": consultas,

        "falhas": falhas,

        "produtos": list(produtos.values())
    }

    salvar_json(pasta_snapshot / "progresso.json", resultado)
    return resultado

salvar_progresso()


# ==========================================
# 5. COLETA COM PAGINAÇÃO
# ==========================================

categorias_finalizadas = set()

for pagina in range(1, MAX_PAGINAS + 1):

    for categoria in CATEGORIAS:

        if len(produtos) >= META_PRODUTOS:
            break

        if categoria in categorias_finalizadas:
            continue

        print("\n--------------------------------")
        print("Categoria:", categoria)
        print("Página:", pagina)

        quantidade_anterior = len(produtos)

        dados = consultar(categoria, pagina)

        if dados is None:

            categorias_finalizadas.add(categoria)

            salvar_progresso()

            time.sleep(INTERVALO)

            continue

        encontrados = dados.get("products", [])

        consultas.append({
            "categoria": categoria,
            "pagina": pagina,
            "dados": dados
        })

        if not encontrados:

            print("Nenhum produto nesta página.")

            categorias_finalizadas.add(categoria)

        else:

            for produto in encontrados:

                adicionar_produto(
                    produto,
                    categoria
                )

            novos = len(produtos) - quantidade_anterior

            print("Produtos recuperados:", len(encontrados))
            print("Novos produtos únicos:", novos)
            print("Total acumulado:", len(produtos))

            if len(encontrados) < PRODUTOS_POR_PAGINA:

                categorias_finalizadas.add(categoria)

        salvar_progresso()

        time.sleep(INTERVALO)

    if len(produtos) >= META_PRODUTOS:
        break

    if len(categorias_finalizadas) == len(CATEGORIAS):
        break


# ==========================================
# 6. RESULTADO FINAL
# ==========================================

resultado = salvar_progresso()
ARQUIVO_NOVO = finalizar_snapshot(
    pasta_snapshot, resultado, versao=args.versao, fonte=URL,
    anterior=ARQUIVO_ANTERIOR, sha256_anterior=sha256_anterior,
)

sessao.close()

print("\n====================================")
print("RESULTADO DA COLETA AMPLIADA")
print("====================================")

print("Produtos anteriores:", TOTAL_INICIAL)

print(
    "Novos produtos:",
    len(produtos) - TOTAL_INICIAL
)

print("Total de produtos únicos:", len(produtos))

print("Consultas com falha:", len(falhas))

if len(produtos) >= META_PRODUTOS:

    print("Meta alcançada!")

else:

    print("Meta parcialmente alcançada.")

print("\nArquivo gerado:")

print(ARQUIVO_NOVO)

print("\nColeta concluída!")
