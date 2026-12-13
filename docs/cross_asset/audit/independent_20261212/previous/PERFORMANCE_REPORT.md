# Mesures de performance

Mesures obtenues localement sur l'hôte d'audit, pas SLO. Une seule mesure par taille dans le microbenchmark. CPU/latence GC, autres processus et pool de threads varient. La mémoire est le RSS maximal de **tout le processus** NumPy/SciPy compris, pas la mémoire marginale XASSET. Charges 50–250 hors limite de configuration runtime (16 instruments), jamais utilisées pour qualifier un service en production.

| Instruments | Barres / actif | Pearson complet avant → après (s, arrondi) | Screening directionnel après, 1 seul délai et horizon (s) |
|---:|---:|---:|---:|
| 10 | 80 | 0,0036 → 0,0036 | 0,032 |
| 50 | 80 | 0,091 → 0,095 | 0,895 |
| 100 | 80 | 0,368 → 0,387 | 3,62 |
| 250 | 80 | 2,332 → 2,362 | 22,68 |

Fichier [preuve brute](FINAL_QUANT_EVIDENCE.json) : CPU du microbenchmark 250 actifs ≈25,10 s et pic RSS processus ≈220 MB décimaux. Signal quadratique du calcul paire-à-paire et de la taille du résultat. La limite UI/API de fenêtres et d'univers est donc utile ; pas extrapoler des 80 barres à cinq ans de M1.

| Système réel / simulé | Mesure exécutée |
|---|---|
| MT5 initial, 8 actifs H4 × 21 j | **5,14 s**, avec pacing et SQLite, somme des RPC de bougies sur tout le test 2,53 s/80 requêtes. |
| MT5 initial, 8 actifs M15 × 4 j | **1,36 s** ; zéro nouvelle insertion au passage incrémental recouvrant. En comptant vérification initiale/collectes/incrément : 4 `account`, 8 `instrument`, 3 `symbols`, 80 `candles`. Sleep explicite et latence sérielle observés. |
| Trésor américain | **0,327 s**, une récupération XML D1, pas un streaming macro. |
| Mission M5 réelle | 3 s entre création et fin (horodatages seconde, **hors import initial**), 8 expériences ; appel DeepSeek 2 s à la même résolution du journal, coût USD 0,00011086. |
| Mission H1 réelle | 2 s création→fin (hors import initial), 8 expériences ; appel DeepSeek 1 s au journal, coût USD 0,000143088. Total déclaré **0,000253948 USD** ; tokens exacts non persistés. |
| Shadow synthétique | 20 SQLite frais : **3,33 ms médiane, 4,47 ms p95 empirique**, mesure du code local et de l'écriture, sans disponibilité broker ni fournisseur en amont. Latence d'émission réelle sur une relation validée non mesurable. |
| API réelle loopback SHADOW | **3,474 s** jusqu'au contrôle complet (23 requêtes incluant polling démarrage), `data-quality` **8,61 ms**/8 lignes, `correlations` **7,33 ms**/64 lignes, `predictions` **1,01 ms**/abstention ; sondage unique sans charge. |
| Stockage d'archive | 4 648 960 / 8 163 328 / 7 417 856 octets, soit ≈20,23 MB décimaux pour les trois DB archivées, hors WAL auxiliaire. Pas de mesure de croissance multi-annuelle. |

**Goulots et actions :** le scheduler relit et re-hashe une partie de l'historique à chaque pas ; mesurer d'abord cache de manifestes immuables et snapshot par lot. Réduire les queries `data-quality`/`correlations` redondantes dans le front et envisager une cache courte par `(market, timeframe, fenêtre)`. Pour >16 actifs, préfiltrer à couverture et famille économiques avant exploration, requêtes groupées et NumPy/Polars après benchmark ; ne pas enlever le cap global sans test de charge du runtime et du broker.
