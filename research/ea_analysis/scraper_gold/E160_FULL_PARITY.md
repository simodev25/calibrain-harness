# E160 — parité complète du rejeu de recherche sur SG-REF-2

Deux règles supplémentaires après [E159](E159_DEFERRAL.md), cumulatives et sans régression.

## 1. Aucune pose le week-end

Dans SG-REF-2, le natif ne place **aucun** ordre un samedi ou un dimanche (0 pose sur 0). Le témoin plaçait un C achat et un C vente le dimanche **25/10/2026 à 23:15**, peu après la réouverture hebdomadaire. Règle portée : aucune nouvelle pose quand `weekday(t) >= 5`. La gestion des positions et les échéances continuent.

## 2. Le créneau de minuit est 00:05, pas 00:00

Sur toute la trace, le natif ne place **jamais à 00:00** : toutes les poses de l'heure 0 sont à **00:05** (ou 00:15/00:30/00:45). Le témoin évaluait aussi 00:00 et y plaçait quatre ordres le lundi 26/10. La grille de décision exclut désormais **00:00** ; 00:05 et les autres quarts d'heure restent.

## 3. Résultat : parité complète du rejeu de recherche

| Bras | E159 | E160 |
|---|---:|---:|
| SG-REF-2 | 2 151/2 786 | **2 786/2 786** |
| E92 `june-warm` | 599/599 | 599/599 |
| E150 `day12/15/16` | 480/455/399 | 480/455/399 |
| Janvier A/B/C/D | 502/502 | 502/502 |
| Janvier A/C/D | 491/491 | 491/491 |
| E84 `long-normal` | 517/7 051 | 517/7 051 |

Sur SG-REF-2, **zéro événement en plus, manquant, déplacé ou différent** sur les 2 786 événements de marché projetés, refus observables tenus à part, **et le solde final correspond au centime** : **22 262,74 USD** des deux côtés. Cinq autres bras sont aussi à parité complète. E84 (deux ans) reste à 517, écart antérieur lié à la dépendance au temps réel de mai documentée en E84.

## 4. Ce que cette parité est, et n'est pas

Le rejeu est un **témoin de recherche** : il lit le flux de cotations et le carnet H1 causal, sans date ni ticket natif, mais il n'est **pas encore** le moteur de production `scheduler.py`, et il n'a pas été confronté à la période indépendante réservée **SG-V1**. La parité ci-dessus porte sur la fenêtre de développement SG-REF-2 et les bras de régression ; elle n'autorise pas le verdict `PARITE_DEMONTREE_DANS_LE_PERIMETRE`, qui exige la validation réservée.

Règles cumulées portées par le témoin : pivot B achat par la clôture Bid de la dernière M1 avant H1 (E155/E156) ; nettoyage férié à 18:00, ordre (moteur, réf décroissante) (E158) ; seuils de spread C/D ≤79 (E158) ; occupation B/D par sens (E159) ; revue C/D consommée seulement en cas d'action (E159) ; aucune pose le week-end ; grille sans 00:00 (E160).

## 5. Reprise

1. Transférer ces règles dans `scheduler.py` derrière un contrat de cycle de vie testé, en conservant les bras de régression à parité.
2. Contrôler la dépendance E84 au temps réel (deux passages identiques qui divergent) avant toute prétention sur les deux ans.
3. Réserver puis confronter la période indépendante **SG-V1** avec deux passages natifs scellés, en événements et soldes.
4. Alors seulement, intégrer Scraper Gold dans Backtest (phase 5).

**Contrôle qualité — OpenCode, 12/12/2026.** Archives E84/E85/E92/E150 vérifiées par empreinte. Comparaison en événements ordonnés, refus observables tenus à part, soldes rapprochés. Suite Python : **1 196 réussis, deux ignorés**. Aucun code de production modifié ; SG‑V1 et Backtest inchangés.
