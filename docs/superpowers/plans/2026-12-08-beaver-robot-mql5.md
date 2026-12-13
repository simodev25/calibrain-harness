# Robot Gold Beaver 962/963 (MQL5) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. No commit or push for this plan unless the user asks.

**Goal:** Livrer un expert MQL5 pour l'or qui reproduit les branches 962 et 963 déjà vérifiées, et prouver dans le testeur MT5 qu'il produit les mêmes 30 traces que les rejeux Python.

**Architecture:** Le MQL5 lit les cotations du testeur et écrit un **journal de décisions** CSV (entrées, modifications, sorties). Un **comparateur Python** (testé par pytest) oppose ce journal aux sorties de `replay_962`/`replay_963`. La logique est un **portage** des modules gelés ; aucun calcul de stratégie nouveau.

**Tech Stack :** MQL5 (MT5, testeur en `1 minute OHLC`), Python 3.12 + pytest pour le comparateur.

**Spec:** `docs/superpowers/specs/2026-12-07-beaver-robot-design.md`.

## Global Constraints

- GOLD.pro M15, `1 minute OHLC`, lot fixe 0,01, dépôt 10 000, levier 1:100, sans optimisation ; fenêtres **2026.10.23–2026.10.31** et **2026.11.03–2026.12.01**.
- **Démo uniquement.** Aucun ordre réel, aucune écriture non demandée sur MT5, aucune décompilation.
- La logique de stratégie vient **du code Python gelé** : `replay_962.py`, `replay_963.py`, `day_breakout.candidates`, `market_transfer.causal_signals`, `short_phases.staged`, `levels.Bars`. On ne les modifie pas.
- Les trois inconnues (26 octobre, réessai 9 octobre, pose hors heure 987/988) ne sont **jamais** corrigées par une exception ; l'écart du 26 octobre est attendu et listé.
- Journal de décisions = format semi-colon, en-tête `time;magic;event;side;price;sl;tp`, `event` ∈ {`entry`,`edit`,`exit_sl`,`exit_tp`,`exit_market`}, `side` ∈ {`buy`,`sell`}, heures serveur `YYYY.MM.DD HH:MM:SS`.

## Review Focus

- La source de cotation de l'expert est le testeur lui-même ; ne jamais reconstruire la bande M1 en MQL5.
- Les pivots H4 et extrêmes de veille sont **agrégés depuis les M1** (buckets alignés époque, extrêmes **bid**), pas les barres natives.
- Le journal doit écrire **chaque** modification de stop, pas seulement la dernière.
- Un test qui passerait sans l'expert (comparateur seul) ne prouve rien : chaque tâche MQL5 doit produire un run réel.
- Le comparateur ne doit pas masquer un extra : `allowed_extras` est explicite et compté à part.

---

### Task 1 : Comparateur Python du journal de décisions

**Files :**
- Create: `research/ea_analysis/beaver/compare_ea.py`
- Test: `tests/test_beaver_compare_ea.py`

**Interfaces :**
- Consumes : `replay_962.Trade962` (champs `entry`, `edits`, `exit`), `replay_962.study`, `replay_963.study`.
- Produces : `parse_journal(text) -> tuple[Trade962, ...]` ; `compare(actual, reference, *, allowed_extras=()) -> dict` avec les clés `matched`, `extra`, `missing`, `allowed`, `ok`.

- [ ] **Step 1: Write the failing test**

```python
def test_parse_journal_groups_entry_edits_exit():
    from research.ea_analysis.beaver.compare_ea import parse_journal
    text = (
        'time;magic;event;side;price;sl;tp\n'
        '2026.11.09 00:00:40;962;entry;buy;10301;9895;15395\n'
        '2026.11.09 00:00:60;962;edit;buy;0;10321;0\n'
        '2026.11.09 00:00:80;962;exit;buy;10321;0;0\n')
    q, = parse_journal(text)
    assert q.entry == (_ts('2026.11.09 00:00:40'), 1, 10301, 9895, 15395)
    assert q.edits == ((_ts('2026.11.09 00:01:00'), 10321),)
    assert q.exit == (_ts('2026.11.09 00:01:20'), 10321, 'sl')


def test_compare_counts_allowed_extra_separately():
    from research.ea_analysis.beaver.compare_ea import compare
    from research.ea_analysis.beaver.replay_962 import Trade962
    ref = (Trade962((1, 1, 100, 96, 151), (), (5, 96, 'sl')),)
    extra = Trade962((2, 1, 100, 96, 151), (), (5, 96, 'sl'))
    r = compare((ref[0], extra), ref, allowed_extras={2})
    assert (r['matched'], r['allowed'], r['extra'], r['missing'], r['ok']) == (1, 1, [], [], True)
    bad = compare((ref[0], extra), ref)
    assert bad['ok'] is False and bad['extra'] == [(2, 1, 100)]


def test_parse_journal_rejects_unknown_event_or_bad_magic():
    import pytest
    from research.ea_analysis.beaver.compare_ea import parse_journal
    with pytest.raises(ValueError, match='event'):
        parse_journal('time;magic;event;side;price;sl;tp\n1;962;hold;buy;1;0;0\n')
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -B -m pytest -q tests/test_beaver_compare_ea.py`
Expected: FAIL, `ModuleNotFoundError: compare_ea`.

- [ ] **Step 3: Implement `parse_journal` and `compare` in `research/ea_analysis/beaver/compare_ea.py`**

`parse_journal` lit l'en-tête, vérifie les colonnes, convertit les prix en centimes (`int(round(x*100))`), regroupe par `(magic, entry_time, side)`, trie les `edit` par seconde, reconstruit un `Trade962`. Rejette un `event` inconnu, une ligne sans `entry` préalable, ou deux `entry` pour la même clé. `compare` indexe `actual` et `reference` par le couple `entry[:2]` (comme `replay_962.compare`), sépare les clés `allowed_extras` (comptées dans `allowed`) du reste (`extra`), et fixe `ok = not extra and not missing and not differences`.

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/python -B -m pytest -q tests/test_beaver_compare_ea.py`
Expected: PASS.

- [ ] **Step 5: Add the reference-side helper and the CLI**

Étendre `compare_ea.py` avec `reference_traces(study_result, period, arm) -> tuple[Trade962, ...]` qui extrait les traces produites par un bras (`without_calendar` / `exploratory_NFP_FOMC`) d'un résultat `study()` de `replay_962` ou `replay_963`. Ajouter son test unitaire (fixture minimale) et vérifier qu'un run de `replay_962.study()` donne **23** traces en `oct`+`nov` (dont l'extra 26 oct) et `replay_963.study()` **8**.

Ajouter une entrée `__main__` : `python -m research.ea_analysis.beaver.compare_ea --journal <csv> --branch {962,963} --period {oct,nov} --arm {without_calendar,exploratory_NFP_FOMC} [--allow <time>]`. Elle imprime le verdict (`ok`, `matched`, `extra`, `missing`) et sort en erreur si `ok` est faux. Tester l'analyse d'arguments sur un journal vide (fixture) : `--branch 962 --period nov --arm exploratory_NFP_FOMC` doit lister les 17 attendues comme `missing`.

- [ ] **Step 6: Commit**

Non demandé : ne pas committer. Laisser les fichiers non suivis.

---

### Task 2 : Squelette de l'expert MQL5 et journal de décisions

**Files :**
- Create: `MQL5/Experts/Beaver962963/Beaver962963.mq5` (sous la base MT5 locale)
- Create: `MQL5/Experts/Beaver962963/Journal.mqh`
- Test: run testeur + `tests/test_beaver_compare_ea.py::test_parse_journal` sur le fichier produit

**Interfaces :**
- Produces : `Journal.mqh` avec `void JInit(string name)`, `void JRow(datetime t, int magic, string event, int side, double price, double sl, double tp)`, `void JClose()`. Le fichier écrit va dans `MQL5/Files/<name>_Decisions.csv`.

- [ ] **Step 1: Write `Journal.mqh`**

Ouvre un `FileOpen(..., FILE_WRITE|FILE_CSV, ';')`, écrit l'en-tête exact, expose `JRow` et `JClose`. `JRow` formate l'heure en `YYYY.MM.DD HH:MM:SS` (heure serveur) et `side` en `buy`/`sell`.

- [ ] **Step 2: Write `Beaver962963.mq5` skeleton**

`OnInit` : `JInit("Beaver962963")`. `OnTick` : ne fait rien d'autre que `Comment()` avec le bid/ask. `OnDeinit` : `JClose()`. Aucune stratégie.

- [ ] **Step 3: Compile and run**

Compiler avec MetaEditor, puis lancer le testeur sur GOLD.pro M15, 1 minute OHLC, 2026.10.23–2026.10.31, lot fixe 0,01 (config type `research/ea_analysis/tester_goldbeaver.ini`, `Expert=Beaver962963\Beaver962963.ex5`).
Expected: le test se termine ; `MQL5/Files/Beaver962963_Decisions.csv` contient l'en-tête seul.

- [ ] **Step 4: Verify**

Run: `.venv/bin/python -B -c "from pathlib import Path; from research.ea_analysis.beaver.compare_ea import parse_journal; print(parse_journal(Path('<MT5>/MQL5/Files/Beaver962963_Decisions.csv').read_text()))"`
Expected: `()`.

---

### Task 3 : Branche 962 dans l'expert

**Files :**
- Create: `MQL5/Experts/Beaver962963/Levels962.mqh`
- Modify: `Beaver962963.mq5`

**Interfaces :**
- Consumes : `Journal.JRow`.
- Produces : `string Decision962(int side, double ask, double bid, datetime now) -> ""` (pas de décision) ou une chaîne `"entry"`.

- [ ] **Step 1: Write the failing expectation (fixture run)**

Run: `.venv/bin/python -B -c "from research.ea_analysis.beaver import replay_962 as r; x=r.study()['periods']; print(sum(a['exploratory_NFP_FOMC']['predicted'] for a in x.values()), sum(a['without_calendar']['predicted'] for a in x.values()))"`
Expected: `23 25` — sert de valeur de référence pour la suite.

- [ ] **Step 2: Implement `Levels962.mqh`**

Reproduire `day_breakout.candidates` : extrêmes **bid** du dernier jour coté, `ask` pour l'achat / `bid` pour la vente, seuil 1 $, **une tentative par sens et par jour**, refus si la veille n'existe pas. Construire les jours depuis les M1 (`iTime`/`iClose` `PERIOD_M1`) et non `PERIOD_D1`. Écrire la ligne `entry` avec les protections `SL = opposé ∓ 400`, `TP = opposé ± 5100` (opposé = bid achat / ask vente).

- [ ] **Step 3: Implement the 962 exit management**

Reproduire `short_phases.staged` pour `magic=962` (gaps vides) : **aucune** modification au fill (`962` n'appartient pas à la famille `987/988/989`). Après un gain ≥ 1 $ (100 centimes), candidat `peak − 80` en espace signé `p = s·quote` ; n'émettre la modification que si `candidate < p` et `candidate − s·stop ≥ 30` ; la sortie suit le bracket serveur (`sl` si `p ≤ s·stop`, `tp` si `p ≥ s·tp`), donc au prix `stop`/`tp`. Chaque modification → `JRow(..., "edit", ...)` ; chaque sortie → `JRow(..., "exit_sl"/"exit_tp", ...)`. Référence des traces exactes : sortie de `reference_traces(962, ...)`.

- [ ] **Step 4: Compile and run (deux fenêtres)**

Testeur, GOLD.pro M15, 1 minute OHLC, lot fixe 0,01, sur `2026.10.23–2026.10.31` puis `2026.11.03–2026.12.01`. Récupérer les deux `Beaver962963_Decisions.csv`.

- [ ] **Step 5: Compare**

Run: `.venv/bin/python -B -m research.ea_analysis.beaver.compare_ea --period oct --arm exploratory_NFP_FOMC` puis `--period nov`.
Expected: `oct` → 5 exactes + extra `2026.10.26 00:00:40` (autorisé) ; `nov` → 17 exactes. Si un run est refusé pour volume, relancer avec un dépôt plus grand et le noter.

---

### Task 4 : Branche 963 dans l'expert

**Files :**
- Create: `MQL5/Experts/Beaver962963/Levels963.mqh`
- Modify: `Beaver962963.mq5`

**Interfaces :**
- Consumes : `Journal.JRow`, les M1.
- Produces : `string Decision963(int side, double ask, double bid, datetime now)`.

- [ ] **Step 1: Reference value**

Run: `.venv/bin/python -B -c "from research.ea_analysis.beaver import replay_963 as r; y=r.study()['titan']; print(sum(a['exploratory_NFP_FOMC']['predicted'] for a in y.values()))"`
Expected: `8`.

- [ ] **Step 2: Implement `Levels963.mqh`**

Reproduire `market_transfer.causal_signals` : pivots H4 (agrégés depuis les M1, buckets alignés époque) confirmés **8 à gauche + 6 à droite**, non dépassés, projetés (475 ppm achat / 610 ppm vente), franchissement à `T−20`, demande à l'ouverture M1 suivante, SL initial `niveau − s·1500`, aucun TP serveur. Écrire `entry` puis, sur la gestion `market_pivot_lifecycle.model` (`next_open`, cible 1360, verrou `cash_530`), les `edit` et `exit`.

- [ ] **Step 3: Compile and run (deux fenêtres)**

Mêmes réglages que Task 3.

- [ ] **Step 4: Compare**

Run: `.venv/bin/python -B -m research.ea_analysis.beaver.compare_ea --branch 963 --period oct` puis `--period nov`.
Expected: `oct` → 1 exacte ; `nov` → 7 exactes.

---

### Task 5 : Intégration et rapport d'écarts

**Files :**
- Create: `research/ea_analysis/beaver/ROBOT_962_963_RESULTATS.md`

- [ ] **Step 1: Run the full acceptance**

Un seul passage par fenêtre avec les deux branches actives, lot fixe 0,01, `1 minute OHLC`. Comparateur sur les deux fenêtres, avec et sans filtre calendaire (option de l'expert).
Expected: **31 traces produites, 30 exactes**, extra = `2026.10.26 00:00:40`.

- [ ] **Step 2: Write the divergence report**

Tableau par fenêtre : traces exactes, extra attendus, extra inattendus, manquantes, différences de seconde/prix/motif. Expliquer chaque écart par une cause identifiée (ordre des ticks du testeur, arrondi, latence) ou le laisser ouvert. Ne pas compenser.

- [ ] **Step 3: Verify**

Run: `.venv/bin/python -B -m pytest -q tests`
Expected: tout vert, y compris `test_beaver_compare_ea.py`.
