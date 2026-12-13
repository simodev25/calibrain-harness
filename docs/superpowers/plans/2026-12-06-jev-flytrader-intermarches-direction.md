# Jev et FlyTrader — Implementation Plan du pilote inter-marchés

> **For agentic workers:** exécution locale avec `superpowers:executing-plans` après revue. Suivre les cases dans l'ordre et ne lancer aucun appel avant le gel complet du lot.

**Goal:** Séparer l'information apportée à Jev par les autres marchés de celle apportée par le score directionnel de FlyTrader.

**Architecture:** Importer les barres natives sous garde du compte et produire une sélection chronologique locale. Geler trois dossiers comparables, envoyer une seule question à Jev via le journal budgété existant, puis vérifier les probabilités contre les clôtures futures.

**Tech Stack:** Python 3.12, MT5 natif sous Wine, NumPy/SciPy/pandas isolés pour FlyTrader, `SystemOneClient`, `BacktestJournal`, pytest.

**Spec:** [Protocole approuvé](../specs/2026-12-06-jev-flytrader-intermarches-direction-design.md).

## Global Constraints

- Découverte 13 juillet–27 septembre 2026 ; évaluation 19 octobre–4 décembre 2026 UTC. 42 créneaux fixes, maximum 133 tentatives et 1 464 463 µUSD réservés ; modèle résolu `typesafe/jev-1.14-20261014`, sans retry ni fallback.
- OANDA TMS démo en lecture seule ; pas d'ordre, d'actualité ou de calendrier, ni changement de Jev, d'Auto-trade, du moteur ou de la watchlist.
- Nouveaux scripts et artefacts sous `data/analyses/2026-12-06-jev-flytrader-intermarches-direction/` (`RUN`). Réutiliser les anciennes sources en lecture uniquement. Pas de fusion ou push.

## Review Focus

1. Une barre horodatée à l'ouverture, un trou ou le décalage d'hiver ne doit jamais être pris pour un rendement disponible.
2. Les plis d'exploration, les labels libérés après `t+60 min` et l'état FlyTrader figé doivent empêcher toute influence du lot final.
3. Les requêtes ne doivent différer que par les blocs annoncés, même si certains signaux manquent ; les renvois sont identiques octet pour octet.
4. Une réponse manquante, un modèle incorrect ou une limite tarifaire doit être compté et ne doit pas provoquer un 134ᵉ envoi.
5. Seuls les triplets complets affectent les comparaisons ; un manque de couverture n'est pas une performance nulle.

### Task 1: Archive et sélection des symboles

**Fichiers :** `RUN/history.py`, `RUN/discover.py`, `RUN/test_discover.py`. **Interfaces :** `lag_return(book, t, minutes) -> float | None` en points de base, `direction(book, t) -> int | None`, `select(discovery_rows) -> list[Signal]`. Un `Signal` a `group`, `symbol`, `minutes`, `mean_gain`, `winning_weeks` et les paramètres de normalisation.

- [ ] Écrire `test_no_open_or_missing_bar`: `lag_return({t:100,t-900_000:99,t+900_000:110},t,15)` vaut `10_000*log(100/99)` ; aucun rendement 60 min si une barre manque. `test_roll_forward`: un label dont la maturité atteint le premier instant de validation n'est pas admis dans l'entraînement ; un candidat instable sur moins de quatre plis n'est pas retenu.
- [ ] Lancer `.venv/bin/python -m pytest -q "$RUN/test_discover.py"` et vérifier le rouge.
- [ ] Importer les sept `.pro` de la période de découverte via la garde de `cohort.py` du test récompense, normaliser les fenêtres en UTC jour par jour. Former des candidats à `08,09,…,18 h` UTC sur les jours ouvrés. Calculer `ctb.forex_direction.features/label` pour EUR/USD. Pour chacun des dix-huit couples possibles, évaluer EUR/USD seul et EUR/USD + un rendement du symbole, avec même L2 (`0,05`) et même sous-échantillon ; six plis hebdomadaires croissants du 17 août au 27 septembre. Ne prendre que le meilleur par groupe si gain moyen >0 et gain sur ≥4 plis ; départager par ordre des symboles de la spec et durée croissante. Publier couverture et candidats non retenus. Écrire `discovery.json` avec hashes et sélection avant toute extraction des issues du lot de test.
- [ ] Rejouer les tests en vert et faire vérifier les sept symboles et l'horloge. Si aucun signal retenu, archiver le diagnostic et ne lancer aucun appel.

### Task 2: Signal directionnel FlyTrader et dossiers gelés

**Fichiers :** `RUN/fly_direction.py`, `RUN/panel.py`, `RUN/test_panel.py`. **Interfaces :** `reward(y: int) -> float`, `freeze_fly(discovery, signals) -> FrozenFly`, `FrozenFly.valence(features) -> float`, `dossiers(ctx, signals, fly_score) -> dict` pour A, B, C ; `freeze_panel()` écrit `frozen-panel.json` et son SHA.

- [ ] Écrire `test_direction_reward_and_frozen_inference`: `reward(1)==0.01`, `reward(0)==-0.01`, aucun update avant l'issue, et même score en rejouant un contexte avant et après un autre. `test_request_diff`: `B−intermarket == A`, `C−flytrader == B` et renvoi de A identique ; pas de date dans les dossiers. Vérifier en rouge avec `.venv/bin/python -m pytest -q "$RUN/test_panel.py"`.
- [ ] Utiliser les primitives `_smell`, `_kc`, `_valence` et `dopamine` épinglées du test précédent, graines `7,17,27,37,47`. En entrée : les trois rendements EUR/USD et un rendement retenu par groupe ; normaliser sur découverte et écrêter les z-scores à ±3. Mapper les six slots olfactifs dans l'ordre `r1,r5,r15,r60,drawdown,volatility`, avec zéro structurel pour un groupe non retenu, jamais pour une cotation manquante. Composer l'oubli M15 comme auparavant durant la découverte ; mettre à jour le poids seulement après label arrivé. Geler poids, normaliseurs et état olfactif. Utiliser une inférence sans mutation sur le lot final. Contrôler les hashes upstream.
- [ ] Construire A avec les rendements EUR/USD, RMS 4 h, heure et cotation de référence anonymisée par construction (pas de niveau spot absolu ni de date) ; B ajoute seulement le symbole, l'horizon et le rendement normalisé de chaque signal ; C ajoute seulement la valence moyenne des cinq graines avec son sens explicite. Une question identique : probabilité que le Last soit strictement supérieur à son niveau actuel dans 60 minutes, et une raison principale. Calculer et geler une fréquence par heure lissée de Laplace et le modèle EUR/USD seul, appris sur découverte. Les labels sont dans un fichier séparé et ne sont jamais injectés dans les requêtes.
- [ ] Une fois la sélection et FlyTrader figés, importer la période finale et vérifier ses labels sur trois M5 natives par M15 au demi-pas courtier, sans imputation. Geler les créneaux valides exacts de la spec, les trois dossiers et le premier renvoi A par semaine. Rejouer les tests en vert. Si moins de 36 dossiers complets ou six semaines admises, rapporter le blocage sans appeler Jev.

### Task 3: Appels budgétés et évaluation

**Fichiers :** `RUN/run_jev.py`, `RUN/score.py`, `RUN/test_run.py`, `RUN/journal.sqlite3` et `docs/recherche/2026-12-06-jev-flytrader-intermarches-direction.md`.

- [ ] Écrire `test_bound_and_identity`: une 134ᵉ tentative, un hash modifié ou un modèle non conforme sont bloqués sans tentative supplémentaire. `test_missing_triplet` : une réponse absente retire la fenêtre des trois bras, mais pas de la couverture prévue. `test_repeat_no_training` : les renvois identiques ne servent ni d'exemples ni de résultats principaux. Lancer les tests en rouge.
- [ ] Réutiliser le flux `hourly.py` du test Jev 60 min : `configured_tariff`, `SystemOneClient(max_retries=0)`, `BacktestJournal` en fichier neuf, réservation avant envoi et validation de l'identité résolue pour chaque réponse. Autoriser uniquement TypeSafe sans fallback. Arrêter sur borne de prix dépassée, identité différente ou trois échecs consécutifs ; ne pas relancer une tentative incertaine. Alterner les six permutations A/B/C par fenêtre ; les renvois exacts sont exécutés après les principaux. Réconcilier coûts confirmés et incertains.
- [ ] Tester hors ligne, vérifier de nouveau démo, Jev et Auto-trade, puis exécuter au plus le nombre de requêtes gelées, sur le modèle autorisé. Reporter états, couverture et coûts sans modifier les réglages.
- [ ] Calculer Brier, différences appariées B−A et C−B (gains = ancienne erreur moins nouvelle), intervalles par blocs de semaines UTC (5 000 réplications, graine 23), contrôle par séance et reruns. Rapprocher indépendamment dossiers, barres de résultat et journal ; lancer les tests ciblés et `.venv/bin/python -m pytest -q tests`. Juge selon les seuils de la spec et conserve la conclusion exploratoire sans recommandation opérationnelle.
