# Plan — Scalpeur de session or M15 (validation puis EA)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Valider puis coder un EA MQL5 qui scalpe l'or en M15 sur les ouvertures de Londres et New York, selon le design approuvé.

**Architecture:** Règles figées (cassure du range des 4 premières bougies de session, stop opposé, objectif 1,5×, sortie ≤2 h, max 2 trades/session, arrêt journée à −1,5 %). Validation dans un moteur d'exécution dérivé du simulateur corrigé de `2026-12-19-gold-m15-audit` (mêmes conventions de coûts et d'anti-anticipation), étendu aux ordres stop d'entrée. Si le critère de passage est atteint, traduction fidèle en EA MQL5 et backtest Strategy Tester en mode M15/OHLC.

**Tech Stack:** Python 3.11 (venv `data/qlib/venv`), stdlib + zoneinfo ; MQL5 pour l'EA ; MT5 Wine pour le backtest terminal.

**Spec:** `docs/superpowers/specs/2026-12-19-gold-m15-session-scalper-design.md`

## Global Constraints

- Compte OANDA TMS **démo** uniquement ; aucune position réelle ; Auto-trade ne sera activé que sur accord explicite à l'étape de déploiement.
- Capital de référence : `CAPITAL = 10000.0`, risque `RISK = 0.005` par trade (identiques au replay de l'audit).
- Coûts : demi-spread de la bougie précédente (`spread` du Bar en USD/oz, issu de `spread.json` × point 0,01), glissement `slip_bp = 0.25`, pas de financement intrajournalier.
- Anti-anticipation : signal calculé uniquement sur bougies clôturées ; exécution à la bougie suivante ou au déclenchement de l'ordre stop ; stop vérifié dès la bougie d'entrée ; ambiguïté stop/objectif résolue en faveur du stop.
- Périodes : entraînement 2022-09-13 → 2025-06-30 inclus ; froid 2025-07-01 → 2026-11-25 (fin des données).
- Grille de calibration : `range_bars ∈ {3, 4, 6}`, `target_mult ∈ {1.0, 1.5, 2.0}`, `min_range_mult ∈ {2.0, 3.0}` ; sélection = profit factor max sur l'entraînement avec ≥ 40 trades d'entraînement.
- Critère de passage froid : net > 0, profit factor > 1,3, drawdown < 10 %.
- `runs/` n'est pas suivi par git : seuls les fichiers sous `docs/` sont committés ; le code du run vit dans `runs/qlib/2026-12-19-gold-session-scalper/`.

## Review Focus

- **Semaine de changement d'heure (mars/octobre)** : la fenêtre doit suivre 08:00 Europe/London et 09:30 America/New_York converties en heure serveur, pas une heure fixe du serveur. Test : `test_session_calendar_dst` (tâche 2).
- **Barrière week-end/férié** : une fenêtre de session vendredi soir ou jour férié peut ne pas avoir 4 bougies consécutives → fenêtre ignorée, pas d'ordre. Test : `test_gap_breaks_window` (tâche 2).
- **Double déclenchement dans la même bougie** (les deux ordres stop touchés avant toute position) : résolu comme une entrée seule, l'autre ordre annulé, ambiguity traitée comme l'audit. Test : `test_both_stops_same_bar` (tâche 3).
- **Arrêt journalier atteint au milieu d'une session** : plus aucune entrée ce jour-là, la position en cours n'est pas liquidée. Test : `test_daily_halt_blocks_entry` (tâche 4).
- **Range trop petit** : aucun ordre si range < `min_range_mult` × demi-spread mesuré ×2 — pas de ticket, pas d'erreur. Test : `test_min_range_rejects` (tâche 3).

---

### Task 1: Scaffolding du run et chargeur de données avec empreintes

**Files:**
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/loader.py`
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/test_loader.py`

**Interfaces:**
- Produces: `load_inputs() -> tuple[list[replay.Bar], replay.Contract]` (import de `2026-12-19-gold-m15-audit/src/replay.py` via `sys.path`), avec empreintes SHA-256 épinglées identiques à celles de l'audit (`2cac1ef6…` pour `gold-m15-mt5.json`, `e872ef91…` pour `spread.json`) et les mêmes vérifications de provenance que `study.py` de l'audit (symbole, timeframe 15, chart_mode last, mode demo, invariants de bougie, timestamps croissants multiples de 900).

- [ ] **Step 1: Write the failing test** — `test_loader.py` vérifie : empreintes valides, `len(bars) == 100398`, `bars[0].ts == 1663046100`, `bars[-1].ts == 1797630300`, `contract.oz_per_lot == 100.0`, et échoue si un SHA-256 est modifié.
- [ ] **Step 2: Run test to verify it fails** — `data/qlib/venv/bin/python -m pytest runs/qlib/2026-12-19-gold-session-scalper/src/test_loader.py -q` → FAIL (module absent).
- [ ] **Step 3: Implement `loader.py`** — copie adaptée de `load_inputs()` de l'audit : lecture des deux fichiers, vérification des hash épinglés, construction des `Bar` avec `spread` en USD (points × 0,01), retour `(bars, Contract)`.
- [ ] **Step 4: Run test to verify it passes** — même commande → PASS.
- [ ] **Step 5: No commit** (runs/ non suivi par git).

### Task 2: Calendrier de sessions (DST-aware)

**Files:**
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/session_engine.py`
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/test_session_engine.py`

**Interfaces:**
- Consumes: `load_inputs()` (tâche 1), `replay.BAR`.
- Produces: `@dataclass SessionWindow: session: str, first_idx: int, window_last_idx: int, orders_from_idx: int, cancel_ts: int` et `session_windows(bars, *, range_bars: int) -> list[SessionWindow]` — fenêtres Londres (08:00 Europe/London) et New York (09:30 America/New_York) converties en timestamps serveur ; fenêtres sans `range_bars` bougies consécutives ignorées ; `cancel_ts = ts(window_last_idx) + BAR + 7200`.

- [ ] **Step 1: Write the failing test** — `test_session_calendar_dst` : le 2025-03-14 (apès bascule US, avant bascule UK) l'ouverture Londres tombe à 08:00 Europe/London converti ; le 2025-10-31 idem après bascule UK ; `test_gap_breaks_window` : un trou > BAR dans la fenêtre ⇒ fenêtre absente ; `test_weekend_absent` : aucun `SessionWindow` samedi/dimanche.
- [ ] **Step 2: Run test to verify it fails** — pytest → FAIL.
- [ ] **Step 3: Implement `session_windows`** — parcours des bougies par jour serveur ; conversion des ouvertures via `zoneinfo` : construire l'UTC de 08:00 Europe/London (resp. 09:30 America/New_York) puis trouver l'index de la première bougie à ts ≥ ouverture ; window = `range_bars` bougies consécutives (pas de trou > BAR).
- [ ] **Step 4: Run test to verify it passes** — pytest → PASS.
- [ ] **Step 5: No commit** (runs/ non suivi).

### Task 3: Modèle d'exécution stop-entry (`SessionMarket`)

**Files:**
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/session_engine.py` (suite)
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/test_session_engine.py` (suite)

**Interfaces:**
- Consumes: `SessionWindow` (tâche 2), `replay.Market` pour ses conventions (`half_spread`, `market_price`, `contract`), `replay.Bar`.
- Produces: `@dataclass Signal: window: SessionWindow, side: int, entry: float, stop: float, target: float` et `@dataclass Outcome: entry_idx: int, side: int, entry_price: float, exit_price: float, known_at: int, reason: str, pnl_r: float` (nouveaux types propres au run, conventions de prix identiques à l'audit) ; `compute_signals(bars, windows, *, range_bars, target_mult, min_range_mult) -> list[Signal]` et `SessionMarket.resolve_signals(bars, signals) -> dict[int, list[Outcome]]`.

- [ ] **Step 1: Write the failing tests** — `test_min_range_rejects` (range < `min_range_mult` × demi-spread ⇒ aucun `Signal`) ; `test_entry_fills_at_stop_price_next_touch` (l'entrée se remplit à `entry` ± glissement à la première bougie dont high/low touche, jamais avant `orders_from_idx`) ; `test_both_stops_same_bar` (deux signaux remplis dans la même bougie avant toute position ⇒ un seul remplissage, l'autre annulé, `ambigu` noté) ; `test_inversion_after_stop` (long stoppé ⇒ le sell stop restant peut remplir et consomme un slot) ; `test_timeout_after_8_bars` (`reason == 'timeout'`, connu à `entry_ts + 8*BAR`) ; `test_pending_cancel` (ordre non touché ⇒ absent des outcomes après `cancel_ts`) ; `test_no_lookahead` (un signal ne peut remplir avant `orders_from_idx`, et `entry`/`stop`/`target` sont fonctions strictes des bougies `[first_idx, window_last_idx]`).
- [ ] **Step 2: Run tests to verify they fail** — pytest → FAIL.
- [ ] **Step 3: Implement** — `compute_signals` : high/low du range, `entry = high (+ask)` / `low (−bid)` avec demi-spread de la bougie courante, `stop` côté opposé, `risk = entry − stop` (long), `target = entry + target_mult × risk` ; `resolve_signals` : parcours bougie par bougie à partir de `orders_from_idx`, remplissage au toucher du stop au prix de l'ordre (± glissement), sortie via stop opposé / objectif / 8 bougies après l'entrée ; toucher du stop dès la bougie d'entrée ; ambiguïté ⇒ stop ; annulation à `cancel_ts`.
- [ ] **Step 4: Run tests to verify they pass** — pytest → PASS.
- [ ] **Step 5: No commit** (runs/ non suivi).

### Task 4: Portefeuille de sessions (slots, arrêt journalier, taille de position)

**Files:**
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/session_engine.py` (suite)
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/test_session_engine.py` (suite)

**Interfaces:**
- Consumes: `Outcome` (tâche 3), `replay.CAPITAL`, `replay.RISK`, `replay.Contract`, conventions de taille (`floor` au `volume_step`, cap 10× equity) de `replay.play`.
- Produces: `play_sessions(market, outcomes_by_idx, *, start_idx, end_idx, max_per_session: int = 2, daily_halt_pct: float = 0.015) -> dict` avec les mêmes clés que `replay.play` (`net_pct`, `drawdown_pct`, `sharpe`, `profit_factor`, `trades`, `skipped`, `win_rate`, `fills`, `curve`).

- [ ] **Step 1: Write the failing tests** — `test_two_trades_per_session` (3ᵉ signal de la session ⇒ `skipped`) ; `test_inversion_consumes_slot` ; `test_daily_halt_blocks_entry` (pertes cumulées du jour ≤ −1,5 % ⇒ plus d'entrée ce jour, position en cours conservée) ; `test_sizing_matches_audit` (même formule que `replay.play` : risque 0,5 %, `volume_step`, `min_lot` ⇒ `skipped`) ; `test_curve_reproducible` (métriques identiques à l'octet sur deux exécutions).
- [ ] **Step 2: Run tests to verify they fail** — pytest → FAIL.
- [ ] **Step 3: Implement `play_sessions`** — un slot unique comme l'audit ; compteur de slots par (jour, session) ; arrêt journalier sur les pertes réalisées du jour ; cash, courbe et métriques calquées sur `replay.play`.
- [ ] **Step 4: Run tests to verify they pass** — pytest → PASS.
- [ ] **Step 5: No commit** (runs/ non suivi).

### Task 5: Calibration sur la période d'entraînement

**Files:**
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/study.py`
- Create: `runs/qlib/2026-12-19-gold-session-scalper/out/calibration.json`

**Interfaces:**
- Consumes: `load_inputs`, `session_windows`, `compute_signals`, `resolve_signals`, `play_sessions` (tâches 1-4).
- Produces: `calibration.json` — pour chaque cellule de la grille (18 cellules) : `net_pct`, `profit_factor`, `drawdown_pct`, `trades`, `win_rate` ; et `selected = {range_bars, target_mult, min_range_mult}` (PF max, ≥ 40 trades).

- [ ] **Step 1: Write the grid runner** — boucle sur les 18 cellules, fenêtre d'entraînement 2022-09-13 → 2025-06-30 23:59:59 UTC, Londres et New York cumulés puis par session séparément.
- [ ] **Step 2: Run** — `data/qlib/venv/bin/python -B src/study.py --mode calibrate` → écrit `out/calibration.json`.
- [ ] **Step 3: Verify selection** — la cellule sélectionnée respecte ≥ 40 trades et le critère est appliqué avant tout regard sur le froid (le script refuse `--mode cold` tant que `selected` n'est pas scellé dans le JSON).
- [ ] **Step 4: No commit** (runs/ non suivi).

### Task 6: Validation froide et rapport

**Files:**
- Create: `runs/qlib/2026-12-19-gold-session-scalper/src/study.py` (suite, mode `cold`)
- Create: `runs/qlib/2026-12-19-gold-session-scalper/out/cold.json`
- Create: `runs/qlib/2026-12-19-gold-session-scalper/report.md`

**Interfaces:**
- Consumes: `selected` de `out/calibration.json` (tâche 5).
- Produces: `cold.json` — métriques froides globales + Londres seul + New York seul + coûts ×2 ; `report.md` avec PASS/FAIL contre le critère (net > 0, PF > 1,3, DD < 10 %) et l'historique complet des chiffres.

- [ ] **Step 1: Write the cold runner** — fenêtre 2025-07-01 → fin de données, paramètres scellés uniquement.
- [ ] **Step 2: Run** — `--mode cold` → `out/cold.json` + `report.md`.
- [ ] **Step 3: Honest gate** — si FAIL : le rapport le dit, aucun EA n'est codé, l'utilisateur décide. Si PASS : tâche 7.
- [ ] **Step 4: No commit** (runs/ non suivi).

### Task 7: EA MQL5 fidèle aux règles figées (gate : PASS froid)

**Files:**
- Create: `runs/qlib/2026-12-19-gold-session-scalper/ea/GoldSessionScalper.mq5`

**Interfaces:**
- Consumes: règles et valeurs de `selected` (tâche 5) codées en dur en constantes d'entrée.
- Produces: EA à un seul symbole/chart (GOLD.pro M15) : identification des fenêtres par conversion des heures GMT (DST Londres/NY gérées par tables d'ajustement semestrielles en paramètres), ordres stop OCO, inversion, timeout 8 bougies, plafond de slots, arrêt journalier, risque 0,5 %, magic number dédié.

- [ ] **Step 1: Write the EA** — un seul fichier, logique strictement alignée sur `session_engine.py` (mêmes constantes, mêmes conventions de prix).
- [ ] **Step 2: Backtest MT5** — Strategy Tester, dépôt 10 000 USD, mode « M15/OHLC », dates = période froide ; compter les fills et comparer au replay Python (tolérance documentée sur les différences d'exécution M15/OHLC vs bar-based).
- [ ] **Step 3: Parity review** — écarts de remplissage > 10 % investigués avant tout déploiement.
- [ ] **Step 4: No commit** (runs/ non suivi ; déploiement démo uniquement après accord explicite de l'utilisateur sur le rapport).