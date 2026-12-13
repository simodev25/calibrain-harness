# FlyTrader à trois signaux — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:executing-plans for inline execution or superpowers:subagent-driven-development if delegation is requested. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Exécuter un replay apparié pour déterminer si les trois voies innées de FlyTrader améliorent les sorties Forex par rapport à des témoins à information égale.

**Architecture:** Pré-calculer les réponses de FlyTrader hors marché. Geler les entrées sur les clôtures Last, exporter uniquement les ticks nécessaires puis scorer les quatre bras dans le même moteur de replay. Vérifier les résultats par un calcul indépendant.

**Tech Stack:** Python 3.12, NumPy/pandas/SciPy isolés pour FlyTrader, SDK MT5 natif sous Wine en lecture seule, pytest.

**Spec:** [`docs/superpowers/specs/2026-12-06-forex-flytrader-trois-signaux-design.md`](../specs/2026-12-06-forex-flytrader-trois-signaux-design.md).

## Global Constraints

- **20 avril au 12 juillet 2026 inclus, UTC** ; quatre symboles `.pro`, une entrée au plus par jour par symbole, aucun changement de période ou de seuil après lecture des résultats.
- Même cassure Last M15, même risque et objectif, horizon de **240 minutes**. Bid/Ask exécutable, trous de plus de **60 secondes** et fills d'entrée ou d'échéance au-delà de **2 secondes** exclus en commun. Slippage de **2 bp** à l'entrée, **5 bp** au stop, **2 bp** au réflexe ou échéance ; frais explicites supposés **0 bp**, spread inclus ; stress de **+1 bp** sur tous les réflexes.
- **Aucun ordre**, réglage, déploiement, appel de modèle, calendrier économique, fusion ou push. Ne pas modifier le compte ni le moteur ; vérifier le même compte démo OANDATMS-MT5, Jev et Auto-trade avant/après.
- Écrire uniquement des fichiers neufs dans `data/analyses/2026-12-06-forex-flytrader-trois-signaux/` (`RUN` ci-dessous), avec le rapport dans `docs/recherche/2026-12-06-forex-flytrader-trois-signaux.md`. Les sources des études précédentes ne sont que lues. Les copies d'artefacts/versionnements restent locaux.

## Review Focus

| Cas à vérifier | Test prévu |
|---|---|
| Mauvais compte, serveur ou mode chart | Tâche 2 : `test_readonly_guard` |
| Inversion long/short, RMS nul ou barre manquante | Tâche 2 : `test_sugar_causal_and_signed` |
| Cotation à l'heure exacte de clôture ou stop concurrent | Tâche 3 : `test_strict_asof_and_stop_priority` |
| Aucun tick exécutable ou historique troué | Tâche 3 : `test_common_coverage` |
| Même danger mais profils distincts, ou réseau répliqué par deux seuils | Tâche 1 : `test_routes_and_equivalence` |

### Task 1: Réponses du vrai FlyTrader

**Fichiers :** `RUN/circuit.py`, `RUN/test_circuit.py`, `RUN/source/flytrader/`, `RUN/response.json`.

**Interfaces :** `route(key: tuple[int, int, int], rates: tuple[float, float, float]) -> str | None` avec `key=(S,B,D)`, `rates=(MN9,DNp01,MDN)` et motifs `giant_fiber`, `moonwalk`, `bitter`. `equivalent_rules(predictions: dict[tuple[int,int,int], bool]) -> list[tuple[int,int]]` parcourt la famille `D >= d or B-S > b`.

- [ ] Écrire `test_routes_and_equivalence` : `route((0,100,10),(0,6,6)) == "giant_fiber"`, `route((0,100,10),(0,5,6)) == "moonwalk"`, `route((0,100,10),(0,5,5)) == "bitter"`, `route((50,100,10),(0,5,5)) is None` ; distinguer deux politiques à danger identique, l'une exactement répliquée par `(50,50)`, l'autre non monotone en `D` et non répliquée.
- [ ] Lancer `.venv/bin/python -m pytest -q "$RUN/test_circuit.py"` et constater que les interfaces manquent.
- [ ] Définir les interfaces et un CLI `circuit.py generate`. Copier les sources locales `brain.py`, `paths.py`, licence et citation ; récupérer uniquement `fly.py` et `circuits.py` au commit GitHub `4ae5c12edd29a18d85338ba25eeaa368ab68ba85`, puis inventorier leurs SHA-256 et ceux des données/caches. Réutiliser les données v783 locales sans les réécrire. Garder les dépendances scientifiques hors de la venv du moteur. Utiliser `Fly._motor` avec `sim_ms=150`, `lesion="none"` et les trois entrées déjà quantifiées, sans appeler `think` ni `end_trade`.
- [ ] Rejouer les tests ciblés : vert. Générer et geler `response.json` avec les 275 triplets, les trois fréquences et les motifs. Vérifier 138 639 neurones, 20 sucre, 20 amer, 314 looming, deux DNp01, MN9/MDN non vides, `(0,0,0)` nul, 11 réponses DNp01 du montage précédent égales à `1e-10` et décision équivalente à `D >= 10`. Si un invariant manque, ne pas scorer le lot. Archiver les versions, les règles équivalentes et les décisions qui varient à danger égal.

### Task 2: Exports et entrées gelées

**Fichiers :** `RUN/native.py`, `RUN/panel.py`, `RUN/test_panel.py`. Réutiliser les méthodes de `data/analyses/2026-12-06-forex-reflexe-simple-multipaires/{native,multi}.py` sans y écrire.

**Interfaces :** `guard(sdk, clock, scope: str, symbols: tuple[str,...]) -> frozenset[str]`, `sugar(book: dict[int,float], at: int, sign: int) -> int | None`. CLI `panel.py prepare` lit `bars.json.gz` par symbole et écrit `panel.json` avec `coverage`, `bars_sha256`, `response_sha256`, `start`, `end` et `rows`. Chaque ligne est le manifeste précédent (`symbol`, `t`, `entry`, `end`, `side`, `sl`, `tp`, `slip`, `stop_slip`, `time_slip`, `fee`, `shock`), plus `sugar` indexé par clôture ; `null` marque un signal non calculable, différent d'un zéro mesuré.

- [ ] Écrire `test_readonly_guard` : une fixture du compte attendu et des quatre `.pro` visibles en mode Last passe ; un compte réel, une autre empreinte, une déconnexion, un serveur différent ou un symbole en mode Bid lèvent sans exporter. Écrire `test_sugar_causal_and_signed` : historique de 16 rendements `.001`, quatre rendements favorables `.001` donnent 150 Hz pour le long et 0 Hz pour le short ; un point postérieur à `at` ne change rien ; enlever une des 21 clôtures ou annuler le RMS donne `None`.
- [ ] Lancer `.venv/bin/python -m pytest -q "$RUN/test_panel.py"` et constater le rouge.
- [ ] Mettre en place `native.py bars|quotes Europe/Warsaw OANDATMS-MT5 <scope> <destination> [panel]`, avec les bornes UTC fixes, les assertions existantes de conversion et l'identité vérifiée avant et après lecture. La source d'empreinte doit être le compte actif confirmé par le harness, jamais un numéro saisi ou affiché. Pas de `symbol_select`, `login` ni API d'ordre. Réutiliser `prepare_symbol` pour former les entrées et ajouter `sugar`. En cas de disponibilité insuffisante, garder les fenêtres inconnues ou interrompre si la source ne peut être vérifiée ; aucun remplacement. Créer les fichiers avec refus d'écrasement.
- [ ] Rejouer les tests ciblés : vert. Noter le statut démo, Jev et Auto-trade via lecture seulement. Lancer l'export `bars` avec le Wine du script `../scripts/metatrader-mcp.sh` et son `../.runtime/python-windows/python.exe` en remplaçant le script serveur par `RUN/native.py`. Geler le panneau (`panel.py prepare`), noter son SHA-256 et seulement ensuite exporter `quotes` depuis ce manifeste. L'export inclut état d'erreur/clé pour chaque fenêtre, bornes du tick avant l'entrée jusqu'à l'échéance + 3 s, et aucune requête hors manifeste sauf les marges prescrites. Re-vérifier le compte et les réglages.

### Task 3: Comparaison et vérification

**Fichiers :** `RUN/replay.py`, `RUN/test_replay.py`, `RUN/verify.py`, `RUN/{scored.json,excluded.json,scores.json}`, `docs/recherche/2026-12-06-forex-flytrader-trois-signaux.md`.

**Interfaces :** `replay(row: dict, ticks: list[tuple[int,float,float]], responses: dict[tuple[int,int,int],tuple[float,float,float]]) -> dict[str,dict]` expose les fills `baseline`, `danger`, `direct3`, `fly3` et les diagnostics. CLI `replay.py score <panel-sha256>` vérifie l'alignement et les empreintes, applique une admissibilité commune (ancien `reflex.admissible`) et rapporte les intervalles appariés par semaine UTC avec `multi.interval`.

- [ ] Écrire `test_strict_asof_and_stop_priority` : à M15, un tick exactement à l'heure de clôture ne nourrit pas `latent_R` ; un stop qui arrive sur le même tick que la sortie programmée gagne et est rempli sur le côté exécutable avec 5 bp. Tester la symétrie long/short du Bid/Ask, un réflexe pendant l'échéance et le pic calculé sans tick futur. Écrire `test_common_coverage` : trou 60 001 ms, prix non fini ou absence du tick dans les 2 s impliquent tous les bras inconnus ; un chemin admissible donne le même prix/instant d'entrée aux quatre bras. Tester le stress : un réflexe en perd l'exact équivalent de 1 bp, aucun autre fill ne bouge, même dans le comparateur.
- [ ] Lancer `.venv/bin/python -m pytest -q "$RUN/test_replay.py"` et constater le rouge.
- [ ] Implémenter le trajet causal : à chaque M15 évaluer avec le dernier tick strictement antérieur, puis programmer au plus tôt à `clôture+1000 ms` ; même priorité et condition d'échéance que l'ancien replay. Comparer les fills du bras danger à `reflex.replay(..., lambda hz: hz >= 10)`. Journaliser les signaux `D/S/B`, la raison et le fill de chaque bras, plus les décisions différentes à `D` égal. Rapport : couverture, motifs de sortie, gain net en R, écarts et intervalles contre chacun des trois témoins, stress. Appliquer le seuil par paire et transversal exact de la spec et ne pas montrer de zéro de performance pour une paire sans données.
- [ ] Vert sur les tests ciblés. Lancer `replay.py score <panel-sha256>` et `verify.py` : le second reconstruit les entrées depuis les M15 et les fills depuis les ticks par indices/bissection, en utilisant le même cahier de calcul mais sans appeler le replay principal. Vérifier toutes les exclusions, les empreintes, le nombre de fills, les intervalles et le stress. Lancer `.venv/bin/python -m pytest -q tests "$RUN/test_circuit.py" "$RUN/test_panel.py" "$RUN/test_replay.py"`.
- [ ] Consigner le résultat par paire et la limite d'attribution si la grille est équivalente. Si couverture insuffisante, rendre le constat inconclusif plutôt que d'ajouter un lot ou de modifier la règle. Confirmer l'état broker et l'absence de changement avec les relevés avant/après ; ne publier ni identifiant de compte ni données sensibles.

## Journal d'exécution

- [x] Task 1 — 275 réponses gelées ; 11/11 réponses au danger seul reproduites ; 6 tests ciblés.
- [x] Task 2 — 240 entrées gelées avant import des ticks ; même compte démo et mêmes réglages avant et après lecture. La revue a imposé des bornes SDK en secondes entières, recoupées localement pour conserver tous les ticks aux jonctions, sans modifier le manifeste ; 8 tests ciblés.
- [x] Task 3 — Recalcul après réexport des mêmes fenêtres ; vérification indépendante des fills et des écarts. Les désaccords de signal sont ventilés par nombre de bras encore ouverts ; 793 tests Python réussis. [Rapport par paire](../../recherche/2026-12-06-forex-flytrader-trois-signaux.md).
