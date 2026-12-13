# Reproduire le benchmark FX hors ligne

**Point d'entrée :** [`../../../BENCHMARK_RESULTS.md`](../../../BENCHMARK_RESULTS.md). Hypothèses, dates et critères : [protocole](PROTOCOL_2026-12-06.md) et [avenant d'approvisionnement avant scores](SOURCE_AMENDMENT_2026-12-06.md). Les scripts n'appellent ni application, ni courtier, ni service d'inférence. Les données publiques et les calculs restent ici.

Depuis la racine du dépôt, avec l'environnement scientifique déjà présent :

```sh
P="$PWD/data/analyses/2026-12-06-forex-flywire-v2-runtime/bin/python"
cd research/global_audit/benchmark
"$P" -B ticks.py                      # hors ligne : vérifie 207 mois et les SHA-256
"$P" -B checks.py                     # invariants indépendants avec prix calculables à la main
"$P" -B run.py                        # écrit les résultats sous outputs/
"$P" -B control.py                    # recoupe la source avec les fragments directs Dukascopy
"$P" -B tables.py                     # génère les tableaux français
"$P" -B verify_results.py             # réconciliation indépendante des exports et du rapport
shasum -a 256 -c ARTIFACTS.sha256      # contrôle de la livraison incl. scores et rapport
```

Environnement alternatif : Python 3.12.11, `numpy==2.2.6`, `pandas==2.2.3`, `pyarrow==19.0.1` (bibliothèque `tzdata` ou base IANA système pour New York). Aucun GPU. `-B` évite les caches Python. Les CSV gzip du replay ont un mtime interne fixé à zéro. Le résultat numérique est réplicable avec les versions indiquées ; la représentation binaire d'une recompression peut varier selon zlib/OS. Pas besoin d'une connexion pour rejouer les mois vérifiés.

### Refaire l'acquisition plutôt que relire le cache

Dans une copie du dossier, retirer **de la copie seulement** `quotes/` et lancer `"$P" -B ticks.py --fetch`. Ce mode récupère uniquement les 207 objets requis depuis [le jeu de ticks public Dukascopy](https://huggingface.co/datasets/expected-value/dukascopy-ticks/tree/2c91278a85c3479b0c3453eb8f3f3402f3b2ecf3), révision verrouillée, et compare la somme SHA-256 des octets de chaque objet à son identifiant Git LFS avant d'en extraire les observations. Les données brutes mensuelles transitent en mémoire ; les SHA-256 et URL sont conservés dans `tick_manifest.csv`. En local, `quotes/<paire>/<mois>.csv.gz` contient la première et la dernière cotation synchrones réellement utilisées, horodatées à la microseconde UTC, le nombre de ticks valides et les extrêmes de chaque côté. `*.csv.meta.json` permet la reprise par mois. Aucun jeton requis. Le miroir ne permet pas de prouver l'intégralité du marché OTC. Le dossier `raw/` contient des archives **complémentaires** BI5 directes, non utilisées par le moteur ; leurs URL et hashes sont dans `outputs/direct_archive_manifest.csv`. `acquire.py` conserve la trace du prototype d'extraction directe du protocole d'origine ; il n'est pas nécessaire de le lancer.

### Sorties

| Fichier dans `outputs/` | Contenu |
|---|---|
| `metrics.csv`, `tables_fr.md` | Toutes les métriques et quatre scénarios de coûts/délai ; tableaux de lecture |
| `bootstrap.csv` | IC de la moyenne, p unilatérale brute et Holm, probabilité de barrière 80 %, quantiles DD et richesse terminale, par période et portefeuille |
| `daily.csv.gz` | Rendements par jour ouvré (zéros compris), règle, horizon, scénario et période ; clé unique |
| `base_trades.csv.gz` | Grand livre du scénario de base : signal, premier tick d'entrée/sortie UTC, sens, spread entier USD/unité, fills, notionnel et P&L USD pour 1 USD initial, coûts/frais et financement |
| `fits.csv` | Bornes d'entraînement et seuils par paire/TF pour chaque semestre et le test final |
| `coverage.csv`, `quality.csv`, `slot_quotes.csv` | Créneaux, abstentions, signaux non servis, disponibilité, spreads, retard réel entre frontière de barre et premier tick |
| `pairs.csv`, `semesters.csv` | Contribution en USD par USD initial et espérance non pondérée par paire ; stabilité semestrielle |
| `direct_vs_mirror.csv` | Concordance bougies directes vs extrêmes temporels des ticks, par mois et côté EURUSD |

`tf` = durée en heures. `final` = bloc final, `wf` = tests semestriels concaténés. `pb` = 1/10 000 ; rendements, drawdowns et probabilités en **fractions** dans les CSV sauf colonnes explicitement `_bp`, `_pips` ou horodatages. `roll` compte les unités journalières de financement (mercredi compte triple). Une case vide = indéfini, notamment PF en absence de pertes et ratios du cash.
