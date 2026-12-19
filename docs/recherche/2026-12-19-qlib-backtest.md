# Backtest · Qlib

Calibrain utilise le dépôt officiel [microsoft/qlib](https://github.com/microsoft/qlib) au tag **`v0.9.8`**, commit `54355232463878d2eebb91fe0ee5fa7fa1f5976c`. Les sources amont ne sont pas modifiées. `ctb/qlib_backtest/` ne contient que l’import/validation des données, les règles du pilote, l’adaptateur de sortie et la supervision. La conversion des données utilise `scripts/dump_bin.py` de Qlib ; `DatasetH`, `LGBModel`, `Exchange` et `SimulatorExecutor` proviennent de Qlib. Pas de deuxième simulateur.

## Reproduire l’environnement local

Depuis `calibrain-harness/`, pour une nouvelle installation sur ce Mac Apple Silicon :

```sh
git clone --depth 1 --branch v0.9.8 --single-branch https://github.com/microsoft/qlib.git data/qlib/upstream
git -C data/qlib/upstream rev-parse HEAD
uv venv --python /opt/homebrew/bin/python3.12 data/qlib/venv
uv pip install --python data/qlib/venv/bin/python \
  -c data/qlib/upstream/.github/ci/constraints.txt ./data/qlib/upstream
```

Utiliser un Python, un build Qlib et une bibliothèque OpenMP de la même architecture. Le Python principal de Calibrain peut rester sous Rosetta. LightGBM ARM utilise `libomp` ARM : installer via Homebrew ARM ou placer une bibliothèque ARM officielle dans `data/qlib/venv/lib/libomp.dylib`, que le worker ajoute à son seul chemin dynamique. Ne pas copier de bibliothèque x86 dans le venv ARM. Le dossier `data/qlib/` est ignoré par Git ; aucun changement à l’environnement Python principal.

Les versions exactes de l’environnement de vérification sont conservées localement dans `data/qlib/native-requirements.txt` (Qlib est fixé par le commit indiqué ci-dessus). La capture du tableau de bord est disponible dans `data/qlib/dashboard.png`.

## Alimenter le tableau de bord hors ligne

Le premier jeu a été extrait d’un snapshot OANDA scellé déjà présent dans les anciens résultats. L’exporteur vérifie l’absence de pages WAL non consolidées et lit une copie temporaire de l’archive ; il n’ouvre pas la base originale avec SQLite. Rien n’est lu depuis `ctb.db` ni depuis le terminal en fonctionnement. Reproduction avec le même snapshot, **uniquement si le fichier de sortie n’existe pas** :

```sh
.venv/bin/python -m scripts.qlib_export_archive \
  data/ctb.db.backtests.sqlite3 d297ae828f3c45e2be377ba7e6f627a5 data/qlib/candles.json
```

Jeu : 3 644 bougies `EURUSD.pro` M15, du 20 oct. au 10 déc. 2026 (UTC). Le prototype vérifie les trous selon la session Forex hebdomadaire à 17 h New York, refuse les autres trous et n’impute aucun prix. Il ne gère pas encore les exceptions fériées. Le run enregistre le hash de l’export ; aucun fichier d’ordres, de positions ou de clés n’est exporté.

L’onglet **Backtest** (`F7`) vérifie la période et les frais, soumet le calcul et affiche courbes brute/nette et exécutions. Dans le journal et le CSV, `at` est un timestamp Unix UTC en secondes, `fee` en unités d’indice simulé. Il s’agit du résultat de cette politique **long/cash en M15**, pas d’un backtest de Jev ou de Gold. Coûts hypothétiques ; pas de lots, marge ou slippage OANDA. La courbe brute réintègre les frais aux mêmes exécutions ; ce n’est pas un second portefeuille réoptimisé sans frais.

Run local de vérification (`0c4862c2ef4349ebb2825192d9d9638e`) : 2 508 observations d’entraînement, 1 078 de test et 58 exclues. À 1 pb par côté, Qlib rapporte 203 allers-retours, −0,20 % brut et −3,98 % net. Ces chiffres vérifient le passage des données jusqu’au rapport ; ils ne qualifient pas une stratégie pour le trading.

L’ancienne API n’est plus enregistrée dans l’application. Le code Python de recherche/diagnostic encore consommé et l’ancienne base d’archives restent intacts. Ni l’étude Choice, ni la configuration live, ni le branchement MT5 n’ont changé.

## Déploiement local (19 décembre 2026)

Release : `data/deploy-qlib-backtest.kMwNhWsG/release` (129 Mo : `ctb/`, `research/`, `scripts/`, `web-next/out/`, `requirements.txt`). Elle contient `ctb/qlib_backtest/` et le `server.py` recâblé. Le dossier `data/qlib/` n’est **pas** copié : le worker le résout depuis `data/qlib`, à côté de `ctb.db`, donc il est partagé entre releases. Rollback : relancer le moteur sur `data/deploy-exunu-watchlist.jvR3dG0g/release`, qui reste intact.

Le moteur a été relancé avec **exactement** l’environnement de l’instance précédente, seules les trois variables dépendant de la release changeant (`CTB_UI_DIR`, `CTB_MT5_ARGS`, cwd). `CTB_DB_PATH`, `CTB_HOME`, `CTB_TRADING_ENABLED=0` et `CTB_RESUME_TRADING=0` sont inchangés.

Vérifié sur l’instance déployée : compte **démo** `mt5:cbd305f6fad56c182f45`, MT5 connecté, aucune erreur d’exécuteur, Auto-trade **toujours désactivé**, route Scraper Gold démarrée avec `execution=on`, `/api/backtests` → 404, `/api/qlib-backtests/catalog` → `ready`, et un vrai backtest lancé par l’API a rendu 203 allers-retours / −3,98 % net, identique au run local.

**Défaut connu, non corrigé :** `scripts/restart-engine.sh` pointe `CTB_UI_DIR` et `CTB_MT5_ARGS` vers des releases sans rapport (`deploy-smc-m15`, `deploy-smc-review`) et son test de santé n’est pas protégé du `set -e`. Lancé tel quel, il redémarrerait l’application avec l’UI et le pont MT5 d’une autre release, et il s’arrête au premier `curl` en échec. La bascule ci-dessus n’utilise donc pas ce script.

## Vérifier sans déploiement

```sh
npm --prefix web-next run build
.venv/bin/python -m tests.browser_qlib_backtest
```

Le test navigateur monte l’application sur un port éphémère avec un moteur sans connexion broker et une base temporaire. Il lance l’authentique worker Qlib avec une copie logique de la source, contrôle le graphe et le CSV, puis ferme le serveur de test. Il ne redémarre pas l’application utilisée pour trader.
