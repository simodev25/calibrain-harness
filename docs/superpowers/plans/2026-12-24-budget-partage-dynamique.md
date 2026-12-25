# Budget partagé piloté par la liste — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Une chaîne de budget partagé v3, pilotée par `configs/portfolio-observer.demo.json` (1 à 8 robots), construite à côté de la chaîne SBG2 du démo sans la modifier.

**Architecture:** `shared_budget.py` calcule des unités entières exactes pour `n` robots ; `scripts/shared-risk-budget.py` publie `SBG3` dans `shared-stop-budget-v3.tsv` ; `SharedStopBudgetV3.mqh` lit un tableau de `n` lignes, retrouve la sienne par (magic, symbole) et contrôle des bornes déduites de `n`, avec un journal v3 à empreinte. Les fichiers SBG2 restent intacts.

**Tech Stack:** Python 3 / pytest, MQL5 (MetaEditor via Wine), C++11 pour les fonctions de calcul.

**Spec:** [docs/superpowers/specs/2026-12-24-budget-partage-dynamique-design.md](../specs/2026-12-24-budget-partage-dynamique-design.md)

## Global Constraints

- 1 à 8 robots ; un symbole par robot ; magic de 10 chiffres ; couple (magic, symbole) unique, même magic sur deux symboles permis.
- Plafond `2 000 000` millionièmes de point ; neutre `2 000 000 // n` ; `s = min(200 000 × n, 600 000)` ; bornes `(2 000 000 − s) // n` à `(2 000 000 + s) // n` ; somme ≤ plafond ; fraîcheur 90 s.
- `SBG3` ≤ 1 024 octets, unités de 1 à 7 chiffres, lignes dans l'ordre de la liste. Fichiers v3 : `shared-stop-budget-v3.tsv`, `shared-stop-journal-v3.bin`, `dashboard-v1.shared-stop-v3-62644067-commissioned.bin`, `shared-stop-owner-v3-<magic>-<symbole>.lck`, sceau `202612240301`.
- Échec fermé : publieur `DISABLED`, EA sans nouvelle entrée ; jamais de repli à 1 % ; stops et sorties jamais conditionnés au garde.
- **Ne pas modifier** `execution_budget.py`, `forward-risk-budget.py`, `SharedStopBudget.mqh`, `SharedStopBudgetMath.mqh`, les bancs SBG2, les sources des EA, `MAIN` ni `VigiePartage2`. Pas de commit. MT5 seulement en laboratoire isolé.

## Review Focus

- Arrondi : 7 robots, robot perdant → exactement `200 000` (test Task 1).
- Fichier `SBG2` lu par le garde v3, ou `SBG3` lu par l'ancien lecteur → refus (tests Task 1 et Task 3).
- Journal ou marqueur v2 présents → ne commissionnent pas la v3 (tests Task 3 et Task 4).
- Liste changée sans nouvel horodatage → empreinte différente refusée (test Task 3).
- Robot retiré avec une position ouverte → plus d'entrée, position toujours comptée (banc Task 5).

---

### Task 0: Archiver les binaires du démo

**Files:**
- Create: `mql5/releases/SharedStopBudget-SBG2-deploye/` : copies des trois `.ex5` de `MAIN/MQL5/Experts/OpenCode/*/`, `SHA256SUMS`, `README.md`

- [ ] **Step 1:** Copier en lecture seule les trois `.ex5` installés ; `SHA256SUMS` ; README : ce sont les binaires SBG2 de `VigiePartage2`, référence de parité.
- [ ] **Step 2:** `shasum -a 256 -c SHA256SUMS` → tout `OK` ; les empreintes égalent celles des fichiers sous `MAIN`.

### Task 1: Calcul et fichier SBG3 en Python

**Files:**
- Create: `ctb/portfolio_observer/shared_budget.py`
- Test: `tests/test_shared_budget_v3.py`

**Interfaces:**
- Produces: `MAX_ROBOTS = 8`, `CAP_UNITS = 2_000_000`, `TTL_MS = 90_000`, `JOURNAL_SEAL = 202612240301`, `JOURNAL_SLOTS = 64` ; `members(registry) -> dict[tuple[int, str], str]` ; `neutral_units(n) -> int` ; `unit_bounds(n) -> tuple[int, int]` ; `build_budget(registry, report, issued_ms, *, broker_ms) -> SharedBudget` (`issued_ms`, `broker_ms`, `mode`, `targets` ordonné) ; `encode_budget(budget) -> str` ; `BudgetReader(members).accept(wire, now_ms, magic, symbol, *, broker_now_ms) -> int`.

- [ ] **Step 1: Tests (RED)**

```python
@pytest.mark.parametrize('n, low, neutral, high', [(1, 1_800_000, 2_000_000, 2_200_000), (3, 466_666, 666_666, 866_666),
                                                   (4, 350_000, 500_000, 650_000), (7, 200_000, 285_714, 371_428),
                                                   (8, 175_000, 250_000, 325_000)])
def test_unit_bounds_follow_the_robot_count(n, low, neutral, high):
    assert unit_bounds(n) == (low, high) and neutral_units(n) == neutral

def test_three_forward_get_the_same_units_as_sbg2():  # build_budget == execution_budget.build_budget targets, neutre et scoré
def test_seven_robots_loser_gets_exactly_the_lower_bound():  # 200000
def test_four_robot_registry_round_trips_through_sbg3():  # en-tête SBG3 … 4 ; 4 lignes 500000 ; END
def test_invalid_registries_are_refused():  # 9 robots ; 2 symboles ; magic 9 chiffres ; couple en double
def test_same_magic_on_two_symbols_is_accepted():
def test_reader_refuses_count_mismatch_bounds_duplicate_unknown_over_cap_stale_and_sbg2():
def test_sbg2_reader_refuses_sbg3():  # execution_budget.BudgetReader
```

- [ ] **Step 2:** `pytest tests/test_shared_budget_v3.py -q` → échec attendu.
- [ ] **Step 3: Implémenter.** Unités exactes en `fractions.Fraction` : neutre `2e6/n`, perdant `(2e6 − s)/n`, gagnant `(2e6 + s·min(1, L/W))/n`, puis `floor` ; perdants/gagnants lus dans `report['recommendations']` (scores ±0,10 R de `policy.py`) ; `ValueError` si l'écart à `target_pct × 1e6` de `policy.py` dépasse 1 unité. Historique non couvert → neutre.
- [ ] **Step 4:** `pytest tests/test_shared_budget_v3.py tests/test_forward_execution_budget.py -q` → tout passe.

### Task 2: Bornes MQL5/C++

**Files:**
- Create: `mql5/Include/OpenCode/SharedStopBudgetMathV3.mqh` (reprend `SharedStopBudgetMath.mqh` avec les changements ci-dessous)
- Test: `tests/test_shared_guard_v3.py`

**Interfaces:**
- Produces: garde d'inclusion `SBG3_MATH_MQH` ; `SBG_MAX_ROBOTS=8`, `SBG_CAP_UNITS=2000000` ; `int SBGNeutralUnits(const int count)` (0 hors 1..8) ; `bool SBGUnitBounds(const int count,int &low,int &high)` ; `SBGRoom`/`SBGAdmissionRoom`/`SBGVolume` identiques sauf `1 ≤ units ≤ SBG_CAP_UNITS`.

- [ ] **Step 1: Tests (RED)** `test_native_bounds_match_python_for_every_robot_count` (n = 0..9, n = 0 et 9 refusés) ; `test_room_accepts_a_four_robot_share` (`SBGRoom(10000,0,0,350000) == 35`) ; reprise des tests SBG2 des deux stops EUR/USD contre la V3.
- [ ] **Step 2:** `pytest tests/test_shared_guard_v3.py -q` → échec attendu.
- [ ] **Step 3:** Implémenter en arithmétique entière.
- [ ] **Step 4:** `pytest tests/test_shared_guard_v3.py tests/test_forward_shared_guard.py -q` → tout passe.

### Task 3: Garde V3

**Files:**
- Create: `mql5/Include/OpenCode/SharedStopBudgetV3.mqh`, `mql5/tests/SharedStopBudgetV3Qualification.mq5`
- Test: `tests/test_shared_guard_v3.py`

**Interfaces:**
- Consumes: Task 2.
- Produces: garde d'inclusion `SBG3_MQH` ; mêmes classes publiques que SBG2 (`CSharedStopBudget::Begin(owner,instrument,direction,wants_pending,price,stop,maximum)`, `Complete(code,order,deal)`, `SBGLogConfigured(magic,symbol)`) ; `struct SBGPacket { long stamp,broker_stamp; int count; long magic[8]; string symbol[8]; int units[8]; ulong fingerprint; }` ; `bool SBGParse(wire,now_ms,broker_now_ms,SBGPacket&)` (SBG3 seulement) ; `int SBGFind(const SBGPacket&,const long magic,const string symbol)` (−1 si absent) ; `ulong SBGFingerprint(const SBGPacket&)` (FNV-1a 64 sur `magic\tsymbole\tunités\n`) ; journal v3 : en-tête 48 octets (sceau, état, stamp, broker_stamp, count, empreinte) puis 2×64 tickets.

- [ ] **Step 1: Tests (RED)** statiques : la V3 n'utilise ni `SBGSlot` ni `gold/eur/gbp`, ni `466666`, ni les noms de fichiers SBG2 ; `split` = `wants_pending`. Banc `SharedStopBudgetV3Qualification.mq5` : SBG3 à 3 et 4 robots, robot absent, 349 999 refusé / 350 000 accepté à 4 robots, 9 lignes, neutre non uniforme, fichier SBG2, empreinte différente au même stamp, en-tête v2 refusé, verrou et journal comme le banc SBG2.
- [ ] **Step 2:** `pytest tests/test_shared_guard_v3.py -q` → échec attendu.
- [ ] **Step 3:** Implémenter depuis `SharedStopBudget.mqh` : `Begin` refuse « robot absent du registre » si `SBGFind < 0`, utilise `units[i]` et `split=wants_pending` ; `SBGLogConfigured` journalise `registry=SBG3`.
- [ ] **Step 4:** `pytest tests/test_shared_guard_v3.py -q` → tout passe.

### Task 4: Publieur v3

**Files:**
- Create: `scripts/shared-risk-budget.py` (même structure que `forward-risk-budget.py`, verrou `shared-stop-publisher-v3.lock`)
- Test: `tests/test_shared_budget_v3.py`

**Interfaces:**
- Consumes: Task 1, noms de fichiers de Task 3.

- [ ] **Step 1: Tests (RED)** : 3 lignes pour la liste démo, 4 pour une liste temporaire à 4 robots ; liste invalide → `DISABLED` dans `shared-stop-budget-v3.tsv` seulement ; `--initialize-journal` crée le journal v3 de `48 + 2×8×64` octets et le marqueur v3, refuse s'ils existent, ne lit ni n'écrit aucun fichier SBG2.
- [ ] **Step 2:** `pytest tests/test_shared_budget_v3.py -q` → échec attendu.
- [ ] **Step 3:** Implémenter.
- [ ] **Step 4:** `pytest tests/test_shared_budget_v3.py -q` → tout passe.

### Task 5: Qualification native en laboratoire isolé

**Files:**
- Create: `mql5/tests/SharedStopBudgetV3GateFixture.mq5`, `scripts/verify-shared-risk-v3-native.py`
- Modify: `scripts/run-forward-risk-tester-fixture.py` (ajouter les bancs V3 à `FIXTURES`, sans changer les entrées SBG2)

- [ ] **Step 1:** Banc `gate` V3 à 4 robots (EURUSD 500 000) : deux stops ≤ équité × 0,25 % chacun ; magic absent → `Begin == 0` ; position d'un robot retiré comptée dans l'exposition ; doublon, annulation, délai après rechargement comme le banc SBG2.
- [ ] **Step 2:** `verify-shared-risk-v3-native.py` compile, dans un laboratoire neuf, les trois EA avec la ligne `#include <OpenCode/SharedStopBudget.mqh>` remplacée par `SharedStopBudgetV3.mqh` dans la copie du laboratoire, et les bancs V3 → `0 errors, 0 warnings`.
- [ ] **Step 3:** Bancs V3 dans le Testeur → `SBG_SELF_TEST_PASS` et `SBG_GATE_PASS`.
- [ ] **Step 4:** Parité garde désactivé : EA compilés en V3 contre binaires de Task 0, mêmes fenêtres de septembre 2024 → mêmes ordres et deals.

### Task 6: Documentation et suite complète

**Files:**
- Create: `docs/shared-risk-budget-v3.md`

- [ ] **Step 1:** Ajout d'un robot par la liste, bornes par nombre de robots, coexistence avec SBG2 et procédure de migration et de retour arrière **non exécutées**.
- [ ] **Step 2:** `pytest -q` → 0 échec ; noter le total.
