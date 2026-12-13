# Comparaison Kairos / Jev / XASSET

**A–F réel : BLOCKED.** Commande exécutée `.venv/bin/python -m ctb.cross_asset.ablation --readiness`. Empêche d'afficher une comparaison fictive et n'envoie aucune requête de modèle.

| Bras | État vérifié |
|---|---|
| A. Kairos seul | Aucun bras distinct qualifié dans `ctb/models.py`; le dossier `ctb/kairos` transporte Jev/System One. |
| B. Kairos + XASSET | Non implémenté ; A déjà indisponible. |
| C. Jev seul | Modèles Jev 1.13/1.14 existants ; pas de cohorte prospective équivalente pour la comparaison. Formulation en sept bins liée au prix de décision, distincte du contrat d'ablation. |
| D. Jev + XASSET | Aucun appel portant ce nouveau contexte vérifié ; le contrat et la politique de Jev sont maintenus. |
| E. XASSET seul | Point continu de rendement log, label SHA et MSE en shadow synthétique ; pas de prédiction issue d'une règle réelle validée ni de classes calibrées. |
| F. Ensemble | Scorer local, aucun ensemble calibré A–F réel. |

Exécuté : fixtures de comparaison pour Brier/BSS, log loss, RPS, ECE et différences appariées. Duplication de fenêtre et information future refusées ; les fenêtres échues sans outcome sont désormais dénombrées au lieu de se confondre avec des fenêtres futures. Ce n'est pas une démonstration de calibration empirique, précision/recall, coût ou latence de modèle en marché. Deux appels DeepSeek ont servi uniquement à **proposer** des règles ; aucun de ces appels n'est un bras A–F.

Plan : gel d'une définition de cible identique réalisable par chaque fournisseur, ajout d'un bras Kairos effectivement supporté ou rapport distinct sans le renommer, collecte prospective des prédictions et latences, baselines/calibration train-only, comparaison appariée des cas communs **et** de la couverture totale. Ne pas enrichir ni substituer les probabilités de production sans comparaison correcte.
