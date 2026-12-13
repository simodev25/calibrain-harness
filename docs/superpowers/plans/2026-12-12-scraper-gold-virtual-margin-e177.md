# Scraper Gold — sortie virtuelle multiple, refus de marge, dépouillement E177

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** reproduire au tick près la fermeture virtuelle multiple et le refus de
marge `10019`, puis dépouiller la fenêtre E177 jusqu'à zéro écart, sans casser
les dix références scellées.

**Architecture :** le moteur Python (`engine.py`) reste un rejeu autonome qui
prend des données historiques et un preset figés ; MT5 n'est jamais une entrée.
On identifie chaque règle manquante par un **contraste natif borné** dans le
testeur dédié `MT5-sg` (une variable changée à la fois sur un flux cloné), on
l'écrit en test rouge/vert, on l'implémente, puis on rejoue les dix bras. Aucun
seuil n'est ajusté sur E177 sans la convertir en régression et réserver une
nouvelle fenêtre vierge.

**Tech Stack :** Python/pytest, MT5 Strategy Tester dédié (`MT5-sg`), labo natif
`sg-b-confirm.mhsWOsng`, comparateur `request_audit.py`.

**Spec :** [mission Scraper Gold](../../../research/ea_analysis/scraper_gold/MISSION.md),
[E169_B_CONFIRMATION.md](../../../research/ea_analysis/scraper_gold/E169_B_CONFIRMATION.md),
et [plan d'intégration Backtest](2026-12-11-scraper-gold-backtest.md).

## Global Constraints

- Contrat : EdgeLab Scraper Gold **v3.9** (`9d1155858d7bd57ef4284f9408461bb5bd1b2200d5d257636e543940e99372e4`),
  build 6380, `GOLD.pro` M15, OHLC 1 minute, délai **100 ms/requête**, dépôt
  **10 000 USD**, levier 1:100, preset complet.
- Tests natifs **uniquement** dans `MT5-sg`, après contrôle d'inactivité ; ne pas
  lancer `run_scraper.sh`, modifier `GOLD.pro`, toucher au terminal principal ni
  à son Auto-trade, ni envoyer d'ordre à un compte connecté. Vérifier que le
  compte est démo avant chaque passage natif. Aucun commit/push/merge demandé.
- Comparaison **stricte, ordre intraseconde conservé** : aucun assouplissement,
  aucune date ni ticket natif codé dans le moteur. Un écart documenté n'est pas
  un écart résolu.
- **Dix gardes de régression** exigées après chaque changement, toutes exactes
  (événements ordonnés **et** solde au centime) : `sg_ref2`, `june_warm`,
  `e150_day12`, `e150_day15`, `e150_day16`, `jan_abcd`, `jan_acd`, `sgv1`,
  **`e168`** (2 591/2 591, 10 522,23 USD), et E177 dès qu'elle progresse.
- E177 (2024.06.05→2024.09.02) est **déjà entrée dans l'identification** : elle
  devient régression. Le verdict final exige une **nouvelle** fenêtre vierge.

## Review Focus

Classes d'entrée que la spec implique mais qu'aucun test de tâche n'exerce
encore ; chacune reçoit son test dans la tâche propriétaire.

1. Un run dont la **première** réjection a `live>0` ou `pending≠8` : le moteur
   ne doit **rien** journaliser (c'est le cas E168).
2. Un run **sans** aucune réjection qualifiante : aucune ligne (E168, 0 refus).
3. Une **seconde** réjection qualifiante après le verrou : rien (E177 01:30).
4. Un tick où ≥2 stops virtuels sont franchis **et** un SL/TP protège une autre
   position à la même seconde (SG-REF-2 12:58:59, 785) : l'ordre natif tient.
5. Un tick où le plus grand ticket franchi porte aussi le suivi le plus serré :
   fermer ne doit pas empêcher la modification attendue.

---

## Phase A — Fermeture virtuelle multiple au même tick

### Faits de référence (à ne pas re-dériver)

Deux ticks seulement, dans toutes les fenêtres scellées, franchissent ≥2 stops
virtuels à la même seconde :

| Fenêtre | Tick | Positions franchies | Natif |
|---|---|---|---|
| SG-REF-2 | 11.25 12:58:59 | `795` C **sell** (vsl 349282), `789` D **sell** (vsl 349232) | ferme **795** seul, **modifie 789** |
| E177 | 06.12 14:30:59 | `61` D **buy** (vsl 232700), `58` A **buy** (vsl 232680) | ferme **61 et 58** |
| SG-REF-4 (2 ans) | E65/E66 | `2615` C sell, `2608` D sell | ferme **2615**, **modifie 2608** |

Deux hypothèses tiennent sur ces trois points : **(A) dépend du sens** (achats
ferment tout, ventes ne ferment que le plus grand ticket) ; **(B) dépend de
l'entrée** (fermer tout ce qui partage la même entrée). Les ventes connues ont
des entrées **différentes**, l'achat E177 une entrée **identique** : il faut un
contraste pour trancher.

### Task A1 : figer les deux contrastes scellés en garde permanente

**Files :**
- Modify: `$O/sg-e167.act/arms.py` (ajouter E177 et E168 aux bras)
- Modify: `research/ea_analysis/scraper_gold/E169_B_CONFIRMATION.md` (section contraste)

**Interfaces :**
- Consomme : `multi_witness.reference(folder, arm, trace_path=None) -> (ref, balance, refusals)`.
- Produit : deux bras supplémentaires dans `arms.py` nommés `e168` et `e177`,
  avec `(folder, arm, years, start, end, engines, trace)`.

- [ ] **Step 1 : ajouter les deux bras** dans `ARMS` de `arms.py` :

```python
('e168', O/'sg-e168.HOLDOUT/sealed', 'sgv2a', (2024,), ts('2024.03.04 00:00:00'), ts('2024.06.04 00:00:00'), 'ABCD', None),
('e177', O/'sg-e177.HOLDOUT.PMyqWKsF', 'v3a', (2024,), ts('2024.06.05 00:00:00'), ts('2024.09.02 00:00:00'), 'ABCD', None),
```

- [ ] **Step 2 : exécuter** `PYTHONPATH="$O/sg-e150.SQoQEi:$O/sg-e147.J7tY4N/native-evidence:$PWD" .venv/bin/python -B "$O/sg-e167.act/arms.py"`.
  Attendu : `e168 prefix 2591/2591 exact True` ; `e177 prefix 281/1758 exact False`.

- [ ] **Step 3 : consigner** dans `E169_B_CONFIRMATION.md` le tableau des trois
  cas ci-dessus, avec les vsl/entrées/tp exacts et la colonne « natif ». C'est la
  preuve de contraste, pas une sortie de moteur.

- [ ] **Step 4 : commit**

```bash
git add research/ea_analysis/scraper_gold/E169_B_CONFIRMATION.md
git commit -m "docs(scraper-gold): record the two sealed multi-virtual-exit contrasts"
```

### Task A2 : contraste natif borné — sens ou entrée ?

**Files :**
- Create: `$O/sg-b-confirm.mhsWOsng/E181Feed.mq5` (flux synthétique, un tick cloné)
- Modify: `$O/sg-b-confirm.mhsWOsng/lab.py` (autoriser `E181Feed`, symboles `a1`/`a2`/`a3`)

**Interfaces :**
- Consomme : le labo `lab.py` (`compile`, `build`, `test`) et
  `E169Feed.mq5` comme modèle de générateur de flux.
- Produit : trois passages natifs sur trois flux qui ne diffèrent que par
  **une** variable de la situation « deux stops virtuels franchis à la même
  seconde ».

- [ ] **Step 1 : construire le flux de contrôle** produisant deux positions de
  **même sens, même entrée**, dont les stops virtuels sont franchis à la même
  seconde (le plus simple : deux stops au même prix déclenchés au même tick, TP
  franchi au fill pour armer le stop virtuel, puis un tick de retour).

- [ ] **Step 2 : dériver deux flux** qui ne changent qu'un champ :
  - `a2` : mêmes positions mais **entrées différentes** (décaler un prix de stop
    d'un pas), tout le reste identique ;
  - `a3` : mêmes positions mais **sens inversé** (ventes), tout le reste identique.

- [ ] **Step 3 : compiler et lancer** :

```bash
.venv/bin/python -B "$O/sg-b-confirm.mhsWOsng/lab.py" compile E181Feed
.venv/bin/python -B "$O/sg-b-confirm.mhsWOsng/lab.py" build a1
.venv/bin/python -B "$O/sg-b-confirm.mhsWOsng/lab.py" test a1
# idem a2, a3, puis remove a1/a2/a3
```

- [ ] **Step 4 : trancher.** Lire dans chaque `.htm`/`.tester.log` combien de
  `market close` et combien de `position modified` à la seconde du franchissement.
  - `a1` (même entrée) ferme les deux **et** `a2` (entrées différentes) n'en ferme
    qu'un → **hypothèse B (entrée)**.
  - `a1` ferme les deux, `a3` (ventes) n'en ferme qu'un, quelle que soit l'entrée
    → **hypothèse A (sens)**.
  - Consigner la ligne de log brute et le numéro de passage.

- [ ] **Step 5 : restaurer** le preset du testeur dédié et vérifier les empreintes
  d'historique protégées (`2023.hcc`, `2024.hcc`) inchangées.

### Task A3 : implémenter la règle confirmée

**Files :**
- Modify: `research/ea_analysis/scraper_gold/engine.py:283-286` (boucle de sortie virtuelle)
- Test: `tests/test_scraper_gold_engine.py` (test hermétique rouge/vert)

**Interfaces :**
- Consomme : `Position.virtual_exit(quote)` (`position_replay.py:66`), le tri
  `sorted(live, reverse=True)` déjà en place.
- Produit : une fonction `virtual_exits(live, quote) -> list[int]` locale à
  `replay`, qui renvoie les refs à fermer selon la règle confirmée, dans l'ordre
  `sorted(live, reverse=True)`.

- [ ] **Step 1 : écrire le test hermétique** (synthetic H1 books + tape, comme les
  tests existants) reproduisant les deux cas :

```python
def test_two_crossed_virtual_stops_close_the_native_set():
    # deux positions de même entrée, stops virtuels franchis au même tick
    ...
    assert closes == [61, 58]          # achats : les deux
    # deux ventes, entrées différentes : le plus grand ref seul
    assert closes == [795] and modifies == [789]
```

  Le test doit échouer avec la boucle actuelle (un seul `market_close`).

- [ ] **Step 2 : lancer** `pytest tests/test_scraper_gold_engine.py::test_two_crossed_virtual_stops_close_the_native_set -v`
  → FAIL (un seul ref fermé).

- [ ] **Step 3 : implémenter** dans `engine.py` en remplaçant le `break` par
  l'appel à `virtual_exits(...)` ; la règle retenue en A2 est appliquée (fermer
  tous les refs pour les achats, ou seulement les refs de même entrée, ou
  seulement le plus grand pour les ventes — selon la ligne tranchée en A2).

- [ ] **Step 4 : lancer** `pytest -q tests` → PASS, puis
  `.venv/bin/python -B "$O/sg-e167.act/arms.py"` → **les dix bras exacts**.

- [ ] **Step 5 : commit**

```bash
git add research/ea_analysis/scraper_gold/engine.py tests/test_scraper_gold_engine.py
git commit -m "fix(scraper-gold): close the native set of virtual exits at one tick"
```

---

## Phase B — Refus de marge `10019`

### Faits de référence (mesurés, à reproduire tels quels)

Le message natif est unique par run : `EdgeLab Scraper Gold MT5 v3.9 | Scrap
<X> <Buy|Sell>Stop | insufficient free margin to cover this and existing pending
orders | retcode=10019 error=0 freeMargin=…`.

| Fenêtre | Réjections du garde-budget | Réjections avec `live==0` **et** `pending==8` | Natif |
|---|---|---|---|
| E177 | 13 104 | 12 110 (1ʳᵉ `06.05 01:15:00` B sell) | **1 message** à `06.05 01:15:00` |
| SG-V1 | 18 381 | 473 (1ʳᵉ `09.02 18:00:00` A buy) | **1 message** à `09.02 18:00:00` |
| E168 | 14 602 | **0** | **aucun message** |

`free_margin` du message = `available_milli_cents // 1000` centimes, exactement
(E177 : 1 000 000 → 10 000,00 USD ; SG-V1 : 1 007 260 → 10 072,60 USD).

Hypothèse : journaliser **la première** réjection où `len(live)==0` et
`len(pending)==8`, **une seule fois par run** (verrou), au moment exact de la
tentative, sans délai de requête.

### Task B1 : test rouge/vert de l'émission

**Files :**
- Test: `tests/test_scraper_gold_cancel_requests.py` (ou nouveau `tests/test_scraper_gold_margin.py`)

**Interfaces :**
- Consomme : `engine.replay(..., refusals=)` (nouveau paramètre produit ici),
  `portfolio_budget.indicative_budget`.
- Produit : `refusals: bool = False` sur `replay`, qui, quand vrai, journalise
  `(t, 'margin_refused', engine, side, 10019, 0, available_milli_cents // 1000, None)`.

- [ ] **Step 1 : écrire le test hermétique** d'un état `live==0`, 8 ordres en
  attente, un candidat refusé → une seule ligne `margin_refused` attendue, aux
  champs exacts ; et un second état `live==1` (ou 9 en attente) → **aucune** ligne.

- [ ] **Step 2 : lancer** `pytest tests/... -k margin_refused -v` → FAIL.

- [ ] **Step 3 : implémenter** dans `engine.py` : ajouter `refusals=False` à la
  signature (`engine.py:129-132`), un verrou `margin_warned = False`, et dans
  `place()` (`engine.py:218-232`) émettre la ligne **avant** le `return` quand
  `refusals` et la condition sont réunies ; ne pas incrémenter `requests`.

- [ ] **Step 4 : lancer** `pytest -q tests` → PASS.

### Task B2 : contraste natif borné — frontière du bruit et du silence

**Files :**
- Modify: `$O/sg-b-confirm.mhsWOsng/E181Feed.mq5` (état `live`/`pending` contrôlé)
- Modify: `$O/sg-b-confirm.mhsWOsng/lab.py` (symboles `b1`…`b4`)

**Interfaces :**
- Consomme : le labo de Task A2.
- Produit : quatre passages qui ne changent que le nombre d'ordres en attente et
  le nombre de positions ouvertes au moment de la tentative refusée.

- [ ] **Step 1 : construire le flux** où l'EA tente un ordre qui échoue en marge,
  avec exactement 8 ordres en attente et 0 position.

- [ ] **Step 2 : dériver** `b2` (9 en attente), `b3` (8 en attente + 1 position),
  `b4` (7 en attente) ; tout le reste identique.

- [ ] **Step 3 : lancer** `compile`, `build`, `test`, `remove` pour `b1`…`b4`.

- [ ] **Step 4 : trancher.** Le message apparaît-il **seulement** sur `b1` ?
  Consigner le nombre de lignes `insufficient free margin` par passage. Si la
  frontière n'est pas nette, ne pas coder une règle ajustée : garder le refus
  **hors** projection et le documenter (voir Task C1).

- [ ] **Step 5 : restaurer** le preset dédié et vérifier les empreintes protégées.

### Task B3 : brancher le comparateur et verrouiller les dix bras

**Files :**
- Modify: `research/ea_analysis/scraper_gold/request_audit.py:86-99` (`main` passe `refusals=True`)
- Modify: `$O/sg-e177.HOLDOUT.PMyqWKsF/compare.py` (comparateur complet)
- Test: `tests/test_scraper_gold_cancel_requests.py`

**Interfaces :**
- Consomme : `request_audit.reference(folder, arm)` (inclut déjà `margin_refused`
  à l'index 7, cf. `request_audit.py:45-48`).
- Produit : `compare.py` compare avec `request_audit.reference` et exige
  `exact == True` refus compris.

- [ ] **Step 1 : ajouter un test** vérifiant que `reference()` d'E177 contient
  bien le tuple `margin_refused` à l'index 8, aux champs `('B','sell',10019,0,1000000)`.

- [ ] **Step 2 : modifier `compare.py`** pour utiliser `request_audit.reference`
  et `engine.replay(..., refusals=True)`.

- [ ] **Step 3 : lancer** `pytest -q tests` puis les dix bras (`arms.py`) → tous
  exacts, **E168 exact sans aucune ligne `margin_refused`**.

- [ ] **Step 4 : commit**

```bash
git add research/ea_analysis/scraper_gold/engine.py research/ea_analysis/scraper_gold/request_audit.py tests/
git commit -m "feat(scraper-gold): journal the observed 10019 margin refusal"
```

---

## Phase C — Dépouillement complet de E177

### Task C1 : comparateur E177 complet et boucle de dépouillement

**Files :**
- Modify: `$O/sg-e177.HOLDOUT.PMyqWKsF/compare.py`
- Modify: `research/ea_analysis/scraper_gold/E169_B_CONFIRMATION.md` (journal des écarts)

**Interfaces :**
- Consomme : `request_audit.reference` et `engine.replay(..., cancel_requests=True, refusals=True)`.
- Produit : un rapport E177 avec `prefix`, `native_next`, `engine_next`, `exact`,
  et les soldes.

- [ ] **Step 1 : lancer** le comparateur complet sur E177 et relever le **premier**
  écart (`prefix`, `native_next`, `engine_next`, soldes).

- [ ] **Step 2 : pour chaque écart**, catégoriser (signal, exécution, portefeuille,
  horloge), écrire le test hermétique qui le reproduit, puis un **contraste natif
  borné** si la règle n'est pas déjà identifiée. Ne jamais coder une date ni un
  ticket natif.

- [ ] **Step 3 : après chaque correction**, relancer les **dix** bras
  (`arms.py`) ; un bras qui cesse d'être exact annule la correction.

- [ ] **Step 4 : répéter** jusqu'à `prefix == 1758 == len(ref)` **et** soldes égaux
  (9 899,05 USD), refus compris.

- [ ] **Step 5 : commit** par correction (message décrivant la règle, pas le cas).

### Task C2 : convertir E177 en régression et réserver une fenêtre vierge

**Files :**
- Modify: `research/ea_analysis/scraper_gold/MISSION.md` (registre des runs scellés)
- Create: `$O/sg-e182.HOLDOUT.XXXXXXXX/` (nouvelle fenêtre)

**Interfaces :**
- Consomme : le modèle de scellement `sg-e177.HOLDOUT.PMyqWKsF/lab.py`.
- Produit : deux passages natifs **identiques** sur une période jamais utilisée
  (proposée : 2024.12.02→2025.03.02), scellés avec `proof/sha256.json`.

- [ ] **Step 1 : ajouter `e177` aux gardes** dans `arms.py` et exiger `exact True`.

- [ ] **Step 2 : réserver et sceller** la nouvelle fenêtre : deux passages
  identiques, empreintes conservées, `native_stable == True`.

- [ ] **Step 3 : comparer** le moteur à la nouvelle fenêtre avec le comparateur
  complet. Zéro écart attendu ; tout écart ouvre une nouvelle itération C1.

- [ ] **Step 4 : mettre à jour** le tableau « Écarts / inconnues bloquant la
  parité » de `MISSION.md` (ses items datent d'E23 et sont couverts par les
  références scellées) et le registre des runs.

### Task C3 : verdict et déblocage Backtest

**Files :**
- Modify: `research/ea_analysis/scraper_gold/MISSION.md`
- Modify: `docs/superpowers/plans/2026-12-11-scraper-gold-backtest.md` (jalon 4)

**Interfaces :**
- Consomme : le rapport de Task C2 (fenêtre vierge, zéro écart).
- Produit : verdict `PARITE_DEMONTREE_DANS_LE_PERIMETRE` **ou** diagnostic
  borné si un écart subsiste.

- [ ] **Step 1 : vérifier** les prérequis : dix bras exacts, E177 exacte, fenêtre
  vierge exacte, `pytest -q tests` vert (hors travail utilisateur `tests/cross_asset`).

- [ ] **Step 2 : écrire le verdict** dans `MISSION.md` avec les empreintes, les
  commandes et les bornes ; si un mécanisme reste non reproductible, livrer le
  diagnostic et le test de reprise, pas une version présentée comme égale.

- [ ] **Step 3 : cocher le jalon 4** du plan Backtest et n'ouvrir le catalogue
  Backtest que si le verdict est atteint.

---

## Self-Review

- **Couverture spec :** (a) sortie virtuelle multiple → Phase A ; (b) refus
  `10019` → Phase B ; (c) dépouillement E177 → Phase C. Le tableau obsolète de
  `MISSION.md` est traité en C2/C3.
- **Étapes :** chaque étape produit une action vérifiable (test, commande,
  mesure) ; les corps de code ne sont donnés que là où la signature ne suffit pas.
- **Types cohérents :** `refusals: bool` sur `replay`, tuple `margin_refused`
  `(t, kind, engine, side, retcode, error, free_margin_cents, suppressed)` aligné
  sur `request_audit.reference` (`request_audit.py:45-48`).
- **Review Focus :** les cinq classes sont couvertes par les tests des Tasks A3,
  B1 et C1.
- **Proportion :** le plan décide (noms, signatures, valeurs, contrastes) sans
  réécrire le moteur.
