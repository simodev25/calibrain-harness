# Gold Beaver Combo (Mode 38) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. No commit or push unless the user asks.

**Goal:** Identifier les règles manquantes du Combo Gold Beaver (entrée Hoggy, pose/distance UBS, priorité d'admission de marge) sur des runs isolés frais, puis porter l'ensemble et le valider sur une fenêtre tenue à l'écart.

**Architecture:** Phase recherche (Python, réutilise les modules existants ; produit des datasets scellés et des règles) ; puis phase assemblage (un clone Python validé hors échantillon) ; puis phase portage (MQL5 dans le testeur). La vérité terrain vient des exports `Bober_*` + logs agents, générés par des runs testeur headless.

**Tech Stack :** Python 3.12 + pytest (recherche) ; MQL5 + testeur MT5 sous Wine (portage) ; scripts `run_ini.sh` / `compile_beaver962963.sh`.

**Spec :** `docs/superpowers/specs/2026-12-08-gold-beaver-combo-design.md`.

## Global Constraints

- `GOLD.pro` M15, **1 minute OHLC**, dépôt 10 000, levier 1:100, hedging, testeur ; **démo uniquement**, aucune écriture MT5, aucune décompilation.
- Lots **natifs** : stops = `solde réalisé × 0,0000116`, arrondi au centième. La marge **mord** ; on la reproduit, on ne la neutralise pas.
- Vérité terrain = exports `Bober_*` + log agent ; chaque run scellé par SHA-256 du CSV et bornes de lignes du log.
- Exécution des testeurs via `research/ea_analysis/beaver/run_ini.sh <ini>` ; compilation via `compile_beaver962963.sh`.
- Aucune règle non résolue n'est corrigée par une exception ; elle est **documentée**.
- Fenêtre **hors échantillon** réservée dès le départ (ex. 2025), jamais lue pendant la recherche.

## Review Focus

- Deux runs sur la même période doivent donner le même journal (déterminisme du testeur) — sinon toute comparaison est vaine.
- L'extracteur doit **échouer bruyamment** si un magic/ligne manque, pas ignorer.
- Une règle trouvée sur une période **doit** être re-testée sur une autre, sinon elle n'est pas validée.
- La marge : la priorité d'admission ne doit pas être « prouvée » sur un échantillon sur-ajusté.
- Le clone ne doit pas lire les ordres natifs pour ses décisions (pas de fuite du futur).

---

### Task 1 : Extracteur de vérité terrain + runner générique

**Files :**
- Create: `research/ea_analysis/beaver/gt_extract.py`
- Test: `tests/test_beaver_gt_extract.py`

**Interfaces :**
- Produces : `read_bober(csv_path) -> tuple[Trade,...]` (champs `pos_id, magic, side, open_time, open_px, volume, close_time, close_px, reason, net`) ; `run_bober(ini) -> Path` (lance le testeur, renvoie le CSV produit) ; `window(trades, first, last) -> tuple[Trade,...]`.

- [ ] **Step 1: Write the failing test** — parser un CSV `Bober_*` d'exemple (fixture de 3 lignes) et vérifier `magic`, seconde d'ouverture, prix, motif ; vérifier qu'une ligne avec un `Magic` non entier lève `ValueError`.
- [ ] **Step 2: Run test to verify it fails** — `.venv/bin/python -B -m pytest -q tests/test_beaver_gt_extract.py` → FAIL (module absent).
- [ ] **Step 3: Implement `gt_extract.py`** — colonnes `;` de l'en-tête `PosID;Magic;...;ReasonClose;Balance` ; dates `YYYY.MM.DD HH:MM:SS` via `au._ts`.
- [ ] **Step 4: Run test to verify it passes.**
- [ ] **Step 5: Commit** — non demandé : ne pas committer.

---

### Task 2 : Runs isolés Hoggy et UBS (données fraîches)

**Files :**
- Create: `research/ea_analysis/tester_gb_m37_<window>.ini`, `tester_gb_m35_<window>.ini`
- Create: `research/ea_analysis/beaver/data/ea_runs/<run>/` (CSV scellés)

**Interfaces :**
- Consumes : `gt_extract.run_bober`.
- Produces : jeux de données scellés par magic/branche sur ≥ 12 mois, + fenêtre hors échantillon (2025) mise de côté.

- [ ] **Step 1: Configurer Mode 37 (Hoggy seul)** — Expert `Market\Gold Beaver.ex5`, `InpFrom`/`To` = grande fenêtre, Mode=37 via le `.set` (comme fait pour 962/963).
- [ ] **Step 2: Lancer et sceller** — `run_ini.sh` ; copier les `Bober_*` ; enregistrer SHA-256 et bornes de log.
- [ ] **Step 3: Idem Mode 35 (UBS seul).**
- [ ] **Step 4: Vérifier** — recompte par magic cohérent avec la décomposition connue (945–953 ≈ Hoggy, 987/988/989 ≈ UBS).

---

### Task 3 : Hoggy — sélection du pivot et première pose

**Files :**
- Create: `research/ea_analysis/beaver/hoggy_select.py`
- Test: `tests/test_beaver_hoggy_select.py`

**Interfaces :**
- Consumes : le dataset Mode 37 (Task 2) ; `levels.Bars`, `pivot_coefficients.project`.
- Produces : `candidates(...) -> ...` produisant les niveaux par branche ; `score(...) -> dict` (poses exactes / produites, secondes exactes).

- [ ] **Step 1: Test** — sur une pose native connue de Hoggy, vérifier que la fonction retrouve le niveau au centime (fixture).
- [ ] **Step 2: Run → FAIL.**
- [ ] **Step 3: Implement** — hypothèses concurrentes (fenêtre de pivot, âge, non cassé, décalage par signature) testées **par cas discriminants**, pas par score agrégé.
- [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Valider sur période distincte** et rapporter poses exactes/produites.

---

### Task 4 : UBS — calendrier de pose et distance de suivi

**Files :**
- Create: `research/ea_analysis/beaver/ubs_pose.py`
- Test: `tests/test_beaver_ubs_pose.py`

**Interfaces :**
- Consumes : dataset Mode 35 ; `short_phases.staged`, `passages.Market`.
- Produces : `pose_clock(...)`, `follow_distance(...)`, `score_ub(poses, exits)`.

- [ ] **Step 1: Test** — 989 : rejouer les sorties d'un fill donné doit donner 37/37 (fixture scellée).
- [ ] **Step 2: Run → FAIL.**
- [ ] **Step 3: Implement** — calendrier (M5/H1/franchissement, `01:02`, reprise 16 h) et distance 987/988 ; départager le `15:15` du 3 nov du `09:15` du 6 nov.
- [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Valider sur période distincte.**

---

### Task 5 : Marge — priorité d'admission

**Files :**
- Create: `research/ea_analysis/beaver/margin_admit.py`
- Test: `tests/test_beaver_margin_admit.py`

**Interfaces :**
- Consumes : runs Combo (Mode 38) sur plusieurs périodes ; le retrait de marge déjà prouvé (`LOGIQUE_DECISION.md`).
- Produces : `admit(requests, free_margin) -> tuple[int,...]` (tickets admis) ; `score_admit(...)`.

- [ ] **Step 1: Test** — un cas à deux requêtes simultanées dont l'ordre natif est connu (fixture).
- [ ] **Step 2: Run → FAIL.**
- [ ] **Step 3: Implement** — tester les ordres de priorité candidats (magic, branche, prix, ticket, direction) ; n'accepter une règle que si elle explique **toutes** les admissions/refus de l'échantillon.
- [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Valider sur une autre période.**

---

### Task 6 : Cycle de vie du carnet d'ordres en attente

**Files :**
- Create: `research/ea_analysis/beaver/pending_book.py`
- Test: `tests/test_beaver_pending_book.py`

**Interfaces :**
- Consumes : runs Combo (Mode 38) ; `native_book.py` (regex PLACEMENT/REMOVAL/STOP).
- Produces : `sweep(book, now, params) -> tuple[keep, cancel]` (balayage périmé, max-at-price, annulation-remplacement) ; `score_book(actual, native)`.

- [ ] **Step 1: Test** — sur un carnet natif scellé, une pose + un remplacement + un balayage périmé connus (fixture).
- [ ] **Step 2: Run → FAIL.**
- [ ] **Step 3: Implement** — `InpStaleSweep` (~1 675 annulations non journalisées), annulation-puis-remplacement, `InpMaxAtPrice`, paramètres fixes (`InpSmoothing=6`, protection « Smooth »).
- [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Valider sur une autre période** ; aucune annulation inexpliquée.

---

### Task 7 : Assemblage du clone Python + validation hors échantillon

**Files :**
- Create: `research/ea_analysis/beaver/combo_clone.py`
- Test: `tests/test_beaver_combo_clone.py`

**Interfaces :**
- Consumes : Tasks 3, 4, 5 ; les modèles de sortie existants.
- Produces : `simulate(ticks, start, end) -> tuple[Trade,...]` (toutes branches + marge) ; `report(actual, native) -> dict`.

- [ ] **Step 1: Test** — le clone, sur la fenêtre d'essai, reproduit un sous-ensemble scellé connu.
- [ ] **Step 2: Run → FAIL.**
- [ ] **Step 3: Implement** — intégrer toutes les branches + la marge ; ne lire aucun ordre natif pour décider.
- [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Valider sur la fenêtre hors échantillon** ; écrire le rapport d'écarts.

---

### Task 8 : Portage MQL5 + acceptation testeur

**Files :**
- Modify: `MQL5/Experts/OpenCode/Beaver962963/Beaver962963.mq5` (ou nouvel expert Combo)
- Create: `research/ea_analysis/beaver/ROBOT_COMBO_RESULTATS.md`

- [ ] **Step 1: Porter le clone** en MQL5 (branches + lot natif + marge/retrait).
- [ ] **Step 2: Compiler** (`compile_beaver962963.sh`) → 0 erreur.
- [ ] **Step 3: Run testeur** sur la fenêtre hors échantillon.
- [ ] **Step 4: Comparer** au natif (comparateur journal ↔ `Bober_*`), écrire le rapport d'écarts.
- [ ] **Step 5: Suite de tests** `.venv/bin/python -B -m pytest -q tests` → tout vert.
