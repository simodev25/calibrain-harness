# Plan d'implémentation — deux mesures de risque dans la Vigie

> **Pour l'exécution :** utiliser `superpowers:executing-plans` ou `superpowers:subagent-driven-development`, tâche par tâche.

**Objectif :** afficher sur chaque robot le risque au stop déjà engagé et sa part du budget théorique, sans les confondre.

**Architecture :** calculer la mesure à partir du rapport d'observation existant, ajouter deux champs au transport V2, rendre les lignes lisibles dans l'indicateur natif. Lire V1 pour permettre une transition sans redémarrage.

**Outils :** Python, pytest, MQL5/CCanvas, MetaEditor isolé.

**Spec :** [Vigie : risque engagé et part du budget par robot](../specs/2026-12-23-vigie-risque-par-robot-design.md).

## Contraintes générales

- Seulement `OANDATMS-MT5:62644067` démo. L'indicateur reste sans bouton, en lecture seule.
- Ne pas modifier le calcul des allocations, les robots, les ordres ni l'Auto-trading, et ne pas redémarrer MT5 pour cette retouche.
- Les variantes d'affichage à faible largeur conservent le risque et la part sans réduire la police nominale de 16/18 px.
- Un export absent ou périmé n'affiche aucun chiffre ancien. Le mode partagé n'est pas activé par l'affichage.

## Points de revue

- Une seule position sans stop ou conversion non disponible : ne pas masquer l'incertitude par un montant calculé sur les autres lignes.
- Une exposition ouverte non attribuée : aucun faux zéro ni conversion d'un compte partiel en compte vide.
- MT5 garde l'ancien binaire en mémoire : seule la preuve du rattachement du nouveau permet d'activer le flux V2.
- Petit graphique : les deux mesures prennent la priorité ; une ligne incomplète n'est pas dessinée.
- Le fichier de budget existe mais le garde n'est pas actif : la cible reste simulée.

### Task 1: Calcul observé et contrat V2

**Fichiers :** `ctb/portfolio_observer/dashboard.py`, `scripts/portfolio-dashboard.py`, `tests/test_portfolio_dashboard.py`.

**Interfaces :** `render_panel(report, registry, now_ms, *, version=1) -> str` ; option CLI `--panel-version {1,2}` (défaut 1). V2 : entête `PO_DASHBOARD_V2`, lignes `robot` V1 inchangées jusqu'à `tone`, puis `risk_amount_text` et `risk_pct_text`. La cible existante (`target`) affiche trois décimales en V2. Pas de champ prétendant que le garde est appliqué.

- [ ] Ajouter les tests RED : `test_v2_per_robot_includes_positions_and_pending` (sur 10 000 €, 30 € position et 20 € ordre du même robot → `50,00 €`, `0,50 %` ; les autres restent à zéro) ; `test_v2_unknown_exposure_never_uses_zero` (une mesure manquante, une exposition non attribuée ou équité invalide → `Inconnu`, `—`) ; `test_v2_cli_invalidates_stale_frame` (entête V2 `unavailable`, aucune ligne `robot`). Un test V1 vérifie le contrat stable au démarrage.
- [ ] Lancer `python3 -B -m pytest -q -p no:cacheprovider tests/test_portfolio_dashboard.py` et vérifier que les nouveaux cas échouent faute de V2.
- [ ] Implémenter l'agrégation par `robot_id` des montants existants, bornés aux nombres finis et non négatifs. Pour l'affichage du montant EUR, utiliser `€` ; pour le pourcentage, diviser la somme par l'équité de la même capture. Respecter les compteurs d'exposition non attribuée et la validité de la capture. Sans risque attribué et dans un relevé complet, renvoyer `0,00 €` et `0,00 %`.
- [ ] Relancer les tests Python ciblés jusqu'au vert. Vérifier la sortie V2 sur une copie privée d'un export du démo, pas dans le dossier du terminal d'exécution.

### Task 2: Rendu MQL5, installation contrôlée et vérification

**Fichiers :** `mql5/Indicators/OpenCode/PortfolioDashboard/PortfolioView.mqh`, `PortfolioLayout.mqh`, `PortfolioDashboard.mq5`, `tests/test_portfolio_dashboard_mql5.py`, `docs/portfolio-dashboard-mql5.md`.

**Interfaces :** `PDParseFrame` accepte V1 (9 champs, risque `Inconnu`) et V2 (11 champs, données porteuses de risque non vides) ; les contrôles d'identité, counts, `run_id`, fraîcheur, plafond et ton restent obligatoires. `PDBuildLayout` réserve une ligne principale et une ligne secondaire par robot selon les polices mesurées.

- [ ] Ajouter les tests RED : `test_native_geometry_preserves_two_measured_rows` (3 blocs de 2 lignes au format standard à 620 px, jamais de bloc partiel en mode compact) ; `test_native_renders_stop_risk_and_simulated_share_without_exec` (les deux valeurs sont utilisées dans le rendu et aucune action d'exécution n'apparaît). Vérifier que V2 tronqué n'est pas accepté, que V1 présente les champs inconnus et que V2 `unavailable` ne conserve pas de lignes.
- [ ] Lancer `python3 -B -m pytest -q -p no:cacheprovider tests/test_portfolio_dashboard_mql5.py` et observer les cas RED.
- [ ] Rendre `ROBOT | RISQUE ENGAGÉ | PART SIMULÉE` en principal, puis positions/ordres, net et score en secondaire ; garder les tailles 16/18 px et la mesure réelle de la hauteur. Versionner le seul indicateur en 1.03 et conserver l'avis de simulation.
- [ ] Relancer les tests ciblés, puis `python3 -B -m pytest -q -p no:cacheprovider tests` ; compiler avec `python3 -B scripts/verify-portfolio-dashboard-native.py --temp-root "$MT5_LAB_ROOT"` ; vérifier l'aspect à largeur normale et réduite si la capture native est disponible.
- [ ] Sur le bon démo, installer le seul indicateur et rattacher uniquement `PortfolioDashboard` sur `AUDUSD.pro`. Confirmer la trace `VIGIE 1.03` avant de redémarrer seulement le pont Python avec `--panel-version 2`. Si le nouveau rattachement n'est pas confirmé, conserver la diffusion V1 et le dire. Comparer les réglages et binaires des trois EA, PID MT5 et absence de garde activé avant et après.
- [ ] Documenter les résultats prouvés et l'état d'installation. Ne pas englober les fichiers non suivis des travaux précédents dans un commit ou une fusion non demandés.
