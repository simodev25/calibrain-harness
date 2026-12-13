# Scraper Gold — reproduction Python (état du portage)

Portage hors ligne de l'expert MT5 **EdgeLab Scraper Gold MT5 v3.9**
(`Scraper Gold.ex5`, SHA-256 `9d115585…`, preset complet `Scraper Gold.set`),
sur `GOLD.pro` M15, testeur 1-minute OHLC, 2026.06.01→2026.12.01.
Registre de mission détaillé : [MISSION.md](MISSION.md).

**Mise à jour E24–E29.** Les anciens scores H1 ±7 étaient contaminés par
des pivots confirmés trop tôt. [`rank_audit.py`](rank_audit.py) utilise des
bougies closes, réconcilie les tickets des deux archives et compare les prix au
centime. Pour C, fenêtres H1 7/5 et invalidation par les M1 closes de l'heure en
cours : 1 050/1 050 prix retrouvés sur SG-REF-4, **conditionnellement aux poses
natives**. Pour ses ventes, 317/325 annulations avant fin de test retrouvées par
le témoin 15 h + révision du niveau H1. Aucun de ces résultats ne vaut parité du
robot autonome.

**Mise à jour E36–E62.** `rank_audit --run 2y` retrouve désormais **1 955/1 955**
prix de pose (`archival_exact`), et `--run 6m` **825/825**, avec l'heure et le
Bid/Ask de chaque pose native. `tick_audit` retrouve les **893/893** prix de
SL modifiés au passage long, aux instants natifs, et **701/701** déclenchements
d'entrée à partir des poses natives et du flux OHLC synthétique. Le modèle
« une édition par tick, priorité au plus grand ticket » est compatible avec
80/80 concurrences certaines ; les seuils de plusieurs moteurs restent ambigus.
`admission_audit` chiffre
les occasions restantes : **158 silences** de C vente sur deux ans malgré
le budget cumulatif et les deux filtres de calendrier testés. Les conditions de
pose autonome et de sortie complète ne sont pas établies ; les archives ont servi à
la recherche et ne sont pas une nouvelle validation réservée.

**Rejeu E70.** `position_replay --run 2y`, bras `placement/intents_only` :
**2 295/2 295** fills, modifications et sorties identiques dans l'ordre
(**867/867** sur six mois). Le simulateur ne reçoit ni fills ni modifications
ni clôtures de positions de référence. Il reçoit toutefois les **poses et
annulations** natives ; l'ordonnanceur autonome et une validation indépendante
restent à établir. Comparaison sur seconde, type, référence d'ordre et prix.

## Périmètre et résultat

**Verdict : `INCOMPLET_REPRENABLE` — la parité n'est pas démontrée.** Le portage
reproduit une partie des décisions observables ; plusieurs règles centrales
restent non identifiées. Aucun P&L n'est présenté comme preuve.

## Règles identifiées (et testées)

| Règle | Couverture mesurée |
|---|---|
| **Brackets** : 8 familles (SL,TP) propres au sens — achat (−9,50/25)(−9/25)(−8/11)(−3/11) ; vente (−9/13)(−5,25/13)(−8,25/20)(−9/12) | 825/825 exactes |
| **Lot** = solde réalisé / 100 000, tronqué au pas 0,001 | 2 780/2 780 poses aux soldes reconstruits, E32a |
| **Carnet de niveaux** : le niveau est un **extremum swing non cassé** | 98,9 % des poses |
| **Sélecteur H1 ±7** (historique) | résultats non causaux, remplacés par E24–E26 |
| **Annulation = remplacement** (même seconde) | 79 % des 551 annulations |
| **Suivi du stop** : ≈ chaque minute derrière l'extrême favorable | partiel (mode achat 1,34 USD) |

## Stabilité et validation

- **Stabilité de la trace extraite** : SG-REF-2 (relance headless) donne une
  trace canonique **strictement identique** à SG-REF-1 (2 796 événements,
  `compare_trace` exit 0) et le même solde final 22 262,74 USD.
- **SG-REF-3** (2025.12.01→2026.06.01) : huit familles de brackets observées.
  Son ancien diagnostic de sélecteur ne démontrait pas un transfert causal.
  Une nouvelle fenêtre devra rester réservée pour le contrôle du modèle autonome.

## Non identifié (bloque la parité)

- **2 engines de niveau** : achat (−8/11) et vente (−9/12) ne suivent pas le
  sélecteur « plus proche » (39 % / 23 %).
- **Ordonnanceur des engines** : quelles branches posent à quel tick (précision
  du générateur non mesurable sans lui) → sur-émission.
- **Horloge/paliers exacts du suivi** ; **annulations résiduelles**.
- **Marge** : ordre d'admission des requêtes simultanées.

## Outils

| Fichier | Rôle |
|---|---|
| `reference/` | trace native scellée (`native_trace.txt`, `native_events.jsonl`, `SHA256SUMS`) |
| `native_trace.py` | extraction canonique de la trace testeur (2 796 événements) |
| `compare_trace.py` | comparateur strict en ordre (tickets jamais comparés) |
| `model.py` | règles identifiées |
| `model_run.py` | générateur de poses + rappel/précision (E8) |
| `validate_holdout.py` | validation hors échantillon (SG-REF-3) |
| `run_scraper.sh` | ancien lanceur partagé ; **ne pas utiliser** pour un test isolé (ferme le terminal partagé) |
| `rank_audit.py` | audit causal conditionné E24–E29 (`--run 6m` ou `--run 2y`) |
| `ledger_audit.py` | diagnostic du lot et réconciliation des deals HTML/journal (E32a) |
| `admission_audit.py` | audit du carnet partagé, budget, silences et comparaison de deux passages (`--run 6m`, `--run 2y`, `--run twins`) |
| `tick_audit.py` | cotations OHLC reconstruites et contrôles conditionnés du stop (`--run 6m` ou `--run 2y`) |
| `position_replay.py` | exécution et gestion des positions, conditionnées aux intentions natives (`--run 6m` ou `--run 2y`) |
| `analyze1.py`, `analyze_levels*.py`, `analyze_trailing.py` | expériences E1–E11 |
| `../../../tests/test_scraper_gold*.py` | contrôles historiques et tests de causalité, séquence et comptabilité |

## Reproduction

```sh
cd calibrain-harness
.venv/bin/python -B -m pytest tests/test_scraper_gold*.py -q
.venv/bin/python -B -m research.ea_analysis.scraper_gold.rank_audit --run 6m
.venv/bin/python -B -m research.ea_analysis.scraper_gold.rank_audit --run 2y
```

E24 et suivants n'ont lancé ni modifié MT5 : cache, journaux et rapports ont
été lus sur place. Les rapports proviennent des passages historiques du registre.
