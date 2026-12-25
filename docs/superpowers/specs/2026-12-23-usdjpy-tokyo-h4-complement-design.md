# USD/JPY à Tokyo : une branche H4 en complément de A

**But.** Tester d'abord **B seule**. La [confirmation Nikkei A](../../recherche/2026-12-23-usdjpy-nikkei-confirmation-mt5.md)
n'est pas modifiée. Si B ne tient pas après frais, ne pas simuler un
portefeuille à partir d'une simple addition de deux comptes.

## Branche B : règle unique, figée avant résultats

- `USDJPY.pro`, jours bancaires japonais identiques à A, sans annonce.
  À **13:00 JST**, utiliser les deux dernières H4 entièrement clôturées
  et l'**EMA 20** des clôtures H4. Achat si dernière clôture au-dessus de
  l'EMA et EMA en hausse ; vente si les deux inégalités sont inversées.
  Sinon, abstention. L'EMA du H4 ouvert n'est jamais utilisée.
- Premier tick tradable de **13:00:01 à 13:00:05 JST**, un seul envoi par
  jour, stop natif **20 pips**, pas de TP, sortie au premier tick à partir
  de **15:00 Tokyo**. Délai simulé 100 ms. Dépôt fictif 10 000 USD, même
  **0,50 % nominal** au stop demandé que A, arrondi des lots vers le bas,
  notionnel ≤10×. Ni horaire, EMA ni stop optimisés sur ces dates.
- Testeur isolé, modèle sur ticks réels OANDA. Reprendre le cache USD/JPY
  de A, du **24/12/2025 au 23/12/2026 exclu**, soit jusqu'au dernier jour
  effectivement joué par A. Même stress statique de **1,7 pip** par trade
  aux lots et au cours de sortie constatés.

## Décision

Publier B seule (net, PF, drawdown d'équité, stress) puis isoler les
opérations de B sur les dates où A **n'a ouvert aucune position**, à la
taille observée sur B. Ce sous-ensemble indique une contribution
potentielle, pas la courbe d'équité d'un portefeuille composé. Consigner
séparément les séances A sans signal et celles sans données suffisantes.

Ne tester A+B au niveau d'un même compte que si B seule franchit
**PF > 1,30**, **net stressé positif** et **drawdown d'équité < 10 %**, et
si sa contribution potentielle aux dates sans entrée A reste positive
sous stress. Dans un éventuel A+B, A est prioritaire et B n'entre pas si A
a déjà tradé : un trade au maximum par jour, même risque et pas de cumul.
Recalculer aussi hors 3 août 2026 à titre descriptif. Même fenêtre déjà
vue, pas de qualification FTMO. Aucun ordre hors Testeur ou changement du
démo et des **2 % partagés**.
