# Forex local à 15 minutes — Implementation Plan

> **For agentic workers:** use `superpowers:executing-plans` on the isolated research files; no release or deployment.

**Goal:** Entraîner en local un modèle EUR/USD à +15 min et mesurer sa valeur face à deux références.

**Architecture:** Extraire les clôtures et les petits voisinages Bid/Ask du compte démo par partition, en conservant le côté exécutable. Entraîner deux candidats locaux, verrouiller le gagnant, puis évaluer et recouper les résultats sur le lot réservé.

**Tech Stack:** Python, MT5 natif via Wine (lecture seule), scikit-learn CPU en environnement scientifique distinct, pytest.

**Spec:** [Modèle dédié 15 minutes](../specs/2026-12-06-forex-local-15m-design.md).

## Global Constraints

- `RUN=data/analyses/2026-12-06-forex-local-15m/`. EUR/USD Last + Bid/Ask, horizon unique de 15 min, fenêtres UTC figées par spec. Pas de nouveau symbole, appel modèle, ordre, changement de réglage, push ou fusion.
- Démo OANDA TMS vérifié avant et après. Aucun comblement. Les imports et les artefacts ne touchent pas les études précédentes.

## Review Focus

1. Un tick après clôture ne devient jamais une entrée du modèle, ni un tick avant délai un fill.
2. Délais, égalité nette et Bid/Ask appliqués dans les deux sens ; no-data exclu, pas classé « aucun ».
3. Coutures à la seconde, heure d'hiver, un verrou de sélection signé avant le lot réservé.
4. Modèle sauvegardé pour symbole et horizon exacts ; pas de sélection sur le lot final.
5. Gain apparié sur exactement les mêmes fenêtres et confusion séparée du rendement ; stress sans changer les décisions.

### Task 1: Données et cible exécutable

**Interfaces:** `snapshot(t, ticks, point) -> dict`, `label(entry, exit) -> dict | None`, `make_rows(doc, split) -> tuple[list, dict]`. `native_15m.py PART SCOPE` écrit `PART.json.gz` avec barres et ticks frontières UTC.

- [ ] RED→GREEN `test_snapshot_asof_and_delay`, `test_both_sides_and_no_trade`, `test_boundary_fills_shared`: le mark est strictement antérieur, seuls les fills dans le délai comptent, l'égalité nette n'est pas un gain, et deux fenêtres adjacentes partagent le même tick.
- [ ] Réutiliser la garde courante du compte et l'enveloppe native en secondes entières ; importer les ticks de chaque session puis ne conserver que `[t−5000,t+2500]` à chaque frontière. Vérifier le mode Last et la conversion Europe/Warsaw par jour ; compter les échecs SDK, ne pas consommer un lot partiel. Ouvrir `test` uniquement si le verrou des modèles existe.
- [ ] Valider la couverture train/validation puis le lot test, sans changer les dates ni les coûts si la couverture est insuffisante.

### Task 2: Apprentissage gelé et résultat

**Interfaces:** `train()` produit `frozen.json` et `candidates.joblib` ; `evaluate()` vérifie leurs signatures et écrit `scores.json` et prédictions appariées.

- [ ] RED→GREEN `test_training_gate_and_symbol`, `test_selection_uses_validation`, `test_both_controls_and_stress`: identité et dates exigées, choix validation uniquement, critères face aux deux témoins et coût stressé sans nouvelle sélection.
- [ ] Entraîner les candidats selon la spec, noter les deux sur validation, conserver le gagnant et sceller données, modèle, versions, symbole/horizon et métrique. Importer le test séparément et l'évaluer exactement une fois.
- [ ] Vérifier par recalcul indépendant les labels, Brier et scores appariés ; rapporter indices de couverture, calibration et diagnostic net sans implication de rentabilité. Lancer pytest projet et ciblé ; conserver localement résultats et modèle même sous le seuil, marqué « recherche seulement ».

## Exécution

- [x] 3 112 entraînements, 788 validations, 1 300 tests Bid/Ask ; modèle arbres retenu sur validation avant import du test.
- [x] Seuil du Brier franchi contre les deux fréquences ; zéro entrée simulée au seuil directionnel prévu. Audit des sept entrées, issues, scores et décisions ; 781 tests. [Rapport](../../recherche/2026-12-06-forex-local-15m.md).
