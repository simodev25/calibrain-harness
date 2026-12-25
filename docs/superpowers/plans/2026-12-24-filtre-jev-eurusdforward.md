# Filtre JEV (1.16) sur EURUSDForward — novembre 2026 — plan d'exécution

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** rejouer EURUSDForward sur novembre 2026 et ne compter comme entrés que les ordres que Jev 1.16 valide (P(TP)>P(SL)) ; rapporter filtré vs non filtré.

**Architecture:** le driver de rejeu existant est paramétré pour EURUSD ; les candidats (ordres stop posés) viennent de la table des ordres du rapport testeur ; les appels JEV passent par la pile `ctb.kairos` existante avec un état construit par `ctb.features.build_state` ; tout est archivé (JSONL + rapports) sous le dossier de preuves du SDD.

**Tech Stack:** Python 3.11 (dépôt), MQL5 testeur via wine (labs existants), OpenRouter (`typesafe/jev-1.16`), pytest.

**Spec:** `docs/superpowers/specs/2026-12-24-filtre-jev-eurusdforward-design.md`

## Global Constraints

- Modèle `typesafe/jev-1.16` ; slug refusé à la sonde ⇒ STOP + rapport, jamais de substitution.
- Règle de validation figée avant lecture : P(target_first) > P(stop_first), côté de l'ordre.
- Plafond dur 0,50 $ d'appels ; chaque appel archivé avec coût ; clé jamais affichée.
- Fenêtre 2026.11.01→2026.12.01, EURUSD.pro M15, ticks réels, lab `forward-risk050-native-EURUSD_pro-a1`, garde désactivé, risque 1,00 %.
- Aucun ordre réel ; sources SBG2 et MAIN intacts ; code local non commité ; horizons = minutes jusqu'à 22:45 heure du rapport (= 16:45 NY EST) le même jour.

## Review Focus

- Heure d'été : novembre est en EST côté US (fin DST le 01/11) ; l'horizon doit venir des horodatages du rapport, pas d'une constante — test : `horizon_min` du trade du 25/11 = 300 (17:45→22:45).
- Côté du bracket lu : un ordre `buy` lit `long_bracket`, un `sell` lit `short_bracket` — test dans `validates`.
- Barrières en % de l'entrée exacte de l'ordre (bp, arrondi `_fmt`) — test : SL 1,30468/entrée 1,30872 ⇒ `sl_bp` = 30,89 bp attendu arrondi.
- Ordre expiré ≠ ordre rempli : les expirés validés n'entrent pas et ne changent aucun P&L — test du groupement.
- Refus slug/erreur modèle répétée ⇒ arrêt propre et rapport, jamais de résultats partiels présentés comme complets.

---

### Task 1: Rejeu EURUSDForward novembre (candidats bruts)

**Files:**
- Modify: `scripts/replay-gbpusdforward-month.py` (options `--ea`, `--symbol`, `--magic`, version du bannière paramétrée ; comportement GBPUSD inchangé par défaut)
- Test: relance réelle du driver (lab)

**Interfaces:**
- Consumes: `get_lab` (outil SBG2, import seulement), `compile_ea`, `run_tester`, `stats` du script existant.
- Produces: `PREUVES/eurusd-nov26-r100.htm` + `.journal.log` (rapport testeur EURUSD novembre).

- [ ] **Step 1: Paramétrer le driver** — `--ea/--symbol/--magic/--version` propagés dans `compile_ea`, `run_tester` (tag, ini), `check_journal` (assert bannière générique + absence `SBG_MODE`).
- [ ] **Step 2: Relancer sur le lab EURUSD** (`--ea EURUSDForward --symbol EURUSD.pro --magic 2026122007 --risks 1.00`) — vérifier : compilation 0/0, bannière `EURUSDForward v1.14: risque=1.00%`, aucun `SBG_MODE`, rapport + journal archivés dans `PREUVES`.

### Task 2: Extracteur de candidats + règle figée (TDD, pur)

**Files:**
- Create: `scripts/jev_gate_test.py`
- Test: `tests/test_jev_gate_test.py`

**Interfaces:**
- Produces: `@dataclass Candidate(placed_cet: str, side: str, entry: float, sl: float, tp: float, filled: bool, horizon_min: int)` ; `parse_orders(html_text: str) -> list[Candidate]` ; `sl_tp_bp(c: Candidate) -> tuple[float, float]` ; `validates(parsed: dict, side: str) -> bool`.
- Consumes: clés de brackets de `ctb/kairos/parse.py` (noms exacts à lire et épingler au test).

- [ ] **Step 1: Écrire les tests rouges** — parse de la table ordres sur le rapport GBPUSD figé d'aujourd'hui : les 2 ordres remplis (SL 1,34058/TP 1,34400 et SL 1,30468/TP 1,31478, horizons 161 et 300 min) ET les ordres posés non remplis des autres séances (`filled=False`, prix/SL/TP exacts) ; `sl_tp_bp` (SL 1,30468, entrée 1,30872 ⇒ sl_bp=30,89) ; `validates` : table de vérité (long, target>stop ; égalité ⇒ refus ; côté absent ⇒ refus).
- [ ] **Step 2: Voir échouer** — `pytest tests/test_jev_gate_test.py -q` → ImportError/échec.
- [ ] **Step 3: Implémenter** parse + bp + règle (lecture directe des probabilités du bracket, aucun réglage).
- [ ] **Step 4: Voir passer** — `pytest tests/test_jev_gate_test.py -q` → PASS ; puis `pytest tests -q` → aucun régression.

### Task 3: État JEV + sonde (1 appel, slug 1.16)

**Files:**
- Modify: `scripts/jev_gate_test.py` (fonction `ask_jev(candidate, store, settings) -> dict`)

**Interfaces:**
- Consumes: `ctb.features.build_state`, `ctb.kairos.client.SystemOneClient.ask`, `build_questions(sl_bp, tp_bp, horizon_min)` ; clé `OPENROUTER_API_KEY` lue dans `~/.local/share/opencode/auth.json` (injection env du processus, jamais imprimée).
- Produces: `probe.json` (état du 1er candidat + réponse archivée : statut, `model_version` metadata, coût).

- [ ] **Step 1: Sourcer l'historique minute de novembre** — règle de choix : archive figée existante couvrant 2026-11 (cherche `data/**` + argument `--history` des essais) sinon M1 reconstruit depuis les ticks du lab (source documentée dans le journal d'appels).
- [ ] **Step 2: Sonde** — 1 appel sur le 1er candidat réel ; vérifier statut `ok`, metadata `model_version` **1.16** (sinon STOP + rapport au propriétaire), coût archivé ≤ plafond.

### Task 4: Boucle d'appels plafonnée

**Files:**
- Modify: `scripts/jev_gate_test.py` (`run_gate(candidates, ...) -> answers.jsonl`)

**Interfaces:**
- Consumes: `ask_jev` (Task 3), plafond 500 000 microusd, une erreur réseau ⇒ 1 relance max puis arrêt propre.
- Produces: `PREUVES/jev-gate/answers.jsonl` (une ligne par décision : horodatages, barrières, probabilités des deux côtés, coût, digest de la requête).

- [ ] **Step 1: Boucle** sur les heures de décision uniques (≤ ~25 appels attendus) ; arrêt immédiat au plafond.
- [ ] **Step 2: Vérifier** — nombre d'appels == nombre de lignes archivées ; somme des coûts ≤ 0,50 $ ; aucun doublon d'horodatage.

### Task 5: Résultat filtré vs non filtré + rapport

**Files:**
- Modify: `scripts/jev_gate_test.py` (`summarize(...)` — tableau final)
- Create: `docs/recherche/2026-12-24-filtre-jev-eurusdforward-novembre.md`

**Interfaces:**
- Consumes: `parse_orders`, `validates`, `answers.jsonl`, deals du rapport testeur (P&L par ticket).
- Produces: tableau par trade (validé ? rempli ? résultat), totaux filtrés/non filtrés, coût ; ledger mis à jour.

- [ ] **Step 1: Résumer** — croiser candidats × réponses × deals ; recalcul des totaux depuis les archives seulement (pas depuis la mémoire).
- [ ] **Step 2: Rédiger** le rapport court (règle figée rappelée, limites d'échantillon, coût) + inscription ledger + preuves copiées.

---
