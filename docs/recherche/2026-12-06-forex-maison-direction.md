# Forex maison v1 — direction d’EUR/USD à une heure

Modèle local entraîné : [model.json](../../data/analyses/2026-12-06-forex-maison-direction/model.json). Cible : probabilité que la clôture Last dans 60 minutes dépasse la clôture actuelle. Score calculable après chaque clôture M15 avec 17 clôtures consécutives ; aucun signal n'est calculé en cas de trou. Aucun ordre ni accès réseau dans les commandes de recherche. Voir le [protocole fixé avant apprentissage](../superpowers/plans/2026-12-06-forex-maison-direction.md).

**Résultat : pas d'avantage démontré.** Entraînement sur 2 885 heures disjointes entre août 2025 et mars 2026 ; test avec poids gelés sur 1 213 autres heures du 30 mars au 28 juin 2026 inclus, soit 13 semaines. À horaires identiques dans le test :

| Prévision | Brier ↓ | Exactitude directionnelle |
|---|---:|---:|
| Forex maison v1 | 0,25007 | 52,10 % |
| Fréquence historique de hausse, apprise avant le test | 0,24939 | 53,67 % |
| Probabilité constante de 50 % | 0,25000 | — |

Gain de Brier face à la fréquence : −0,00068 (intervalle descriptif à 95 % par semaines : −0,00161 à +0,00023), 4 semaines gagnées sur 13. La fréquence apprise (49,05 %) signifie que la référence répond toujours « pas de hausse » au seuil de 50 %. Le modèle a prévu en moyenne 48,95 % de hausse, contre 46,33 % observés. Pas de conclusion sur les profits ou sur les autres paires. Ces archives ont servi à d'autres recherches mais leurs résultats directionnels n'ont pas servi à ajuster cette v1.

## Utilisation depuis la racine

```bash
# Probabilité à une clôture historique (exemple du lot de test).
.venv/bin/python -m scripts.forex_direction predict --at 2026-03-30T01:30:00Z

# Réentraîner à l'identique dans un nouveau dossier.
.venv/bin/python -m scripts.forex_direction train --out data/analyses/forex-direction-reproduction
```

Les poids, la standardisation et la version des six variables sont sauvegardés ensemble. [Scores par semaine](../../data/analyses/2026-12-06-forex-maison-direction/scores.json) · [Prédictions datées](../../data/analyses/2026-12-06-forex-maison-direction/predictions.csv). Les 1 213 issues et probabilités ont été recalculées depuis les clôtures M5. Le modèle reste hors du moteur de trading.
