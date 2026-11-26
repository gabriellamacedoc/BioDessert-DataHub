# Restaurar o backup local do BioDessert-DataHub

Cada versão em `backups-locais/` contém um `BioDessert-DataHub-<versão>.tar.gz` e seu arquivo `.tar.gz.sha256`. A versão registra a data e hora do Recife. O arquivo compactado reúne código, testes, documentação, gráficos e dados, com um manifesto `SHA256SUMS` de todos os arquivos preservados. Conserve o pacote e o checksum juntos em armazenamento de acesso restrito. Dados brutos podem conter metadados de contribuidores da fonte.

## 1. Verificar e extrair em um diretório novo

No macOS, entre no diretório da versão que deseja restaurar e execute o bloco. Troque o nome de exemplo pelo nome do pacote.

```bash
pacote='BioDessert-DataHub-AAAAMMDDTHHMMSS-0300.tar.gz'
shasum -a 256 -c "$pacote.sha256" &&
  destino="$(mktemp -d "${TMPDIR:-/tmp}/biodessert-restaurado.XXXXXXXX")" &&
  tar -xzf "$pacote" -C "$destino" &&
  cd "$destino" &&
  shasum -a 256 -c SHA256SUMS &&
  shasum -a 256 -c docs/snapshot-v2.sha256
```

No Linux, use `sha256sum -c` no lugar de `shasum -a 256 -c`. Em caso de falha, interrompa a restauração e recupere uma cópia íntegra do pacote. Mantenha a estrutura de diretórios extraída. Ela preserva os caminhos esperados pelo código e os IDs dos SQLite. O pacote recupera a árvore de trabalho. O diretório `.git`, a identidade de autor e o ambiente virtual são locais à instalação.

## 2. Verificar os bancos

Na raiz restaurada, execute com Python 3.14. A checagem abre os bancos em modo somente leitura.

```bash
python3.14 -B - <<'PY'
import sqlite3
from contextlib import closing
from pathlib import Path

bancos = sorted(Path("data").rglob("*.db"))
if len(bancos) != 7:
    raise SystemExit(f"Esperados 7 SQLite no backup inicial, encontrados {len(bancos)}")
for banco in bancos:
    with closing(sqlite3.connect(banco.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise SystemExit(f"Falha de integridade em {banco}")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise SystemExit(f"Falha de chave estrangeira em {banco}")
    print(f"OK {banco}")
PY
```

## 3. Recriar o ambiente e testar

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
unset BIODESSERT_DB_PATH
PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -s tests -v
python -m uvicorn app.main:app
```

Em `http://127.0.0.1:8000/`, confira `versao` igual a `2.2.0` e `versao_dados` igual a `2.1`. Confira também `/evidencias/resumo` e `/dashboard/`. O catálogo padrão restaurado está em `data/processed/curada_v2_1/biodessert_v2_1.db`, e o banco científico em `data/evidencias_cientificas.db`. A candidata em `data/processed/candidata_v3_0/` fica preservada para análise. A restauração usa os arquivos existentes no pacote e dispensa nova coleta, migração e regeneração dos bancos.
