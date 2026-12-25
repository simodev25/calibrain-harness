# USD/JPY New York : réaction retardée à un choc du S&P 500

## Source et hypothèse

[Ranaldo et Söderlind, *Safe Haven Currencies*, Review of Finance (2010)](https://alexandria.unisg.ch/entities/publication/1a8fa0f0-a37f-4c85-a01a-e71ebc2a9eff)
observent sur 1993–2008 une appréciation du yen contre dollar lorsque les
actions US baissent. Ils ne prouvent ni une avance de l'indice à cette
heure ni un gain au prix d'exécution de ce courtier. Tester la poursuite
en USD/JPY **après** une baisse observée de l'indice, plutôt qu'une
cassure ou la réversion de l'USD/JPY déjà écartées. Aucun signal d'annonce.

## Règle figée

- À **10:00 New York**, observer **`US500.pro`** (CFD indiciel OANDA,
  pas l'indice cash ni un future CME exact) sur deux M15 closes **09:30–10:00**.
  Créer un signal si la baisse ouverture 09:30 → clôture 10:00 est
  d'au moins **0,30 %**. Si les deux bougies ne sont pas présentes et
  consécutives, abstention. Aucun trade sur l'indice.
- Stratégie : **vendre USD/JPY** sur ce choc. Témoin : **acheter USD/JPY**
  sur le même choc, avec les mêmes heures et sorties. Pas de sens choisi
  après coup. Premier tick USD/JPY entre 10:00:01 et 10:00:05, un trade
  par jour, stop 20 pips, pas de TP, sortie après une heure depuis le
  remplissage. Risque demandé 0,50 % au stop, lots arrondis par défaut
  et notionnel ≤10× sur le compte fictif du Testeur.
- Période visée **01/01/2023–23/12/2026 exclu**, même historique USD/JPY
  et même protocole de coûts que le [duel NY précédent](../specs/2026-12-23-usdjpy-new-york-retour-moyenne-design.md).
  Couverture US500 à contrôler séparément ; aucune bougie simulée par
  interpolation. Testeur MT5 isolé, ticks réels pour **USD/JPY**, 10 000
  USD fictifs et délai simulé 100 ms. Le CFD US500 est consommé en M15,
  sans prétendre certifier son flux tick sur toute la période.
- Comparer les jours/sens, les résultats des deux blocs 2023–2024 et
  2025–22/12/2026, PF, DD d'équité et stress statique de +1,7 pip par
  trade. Minimum 100 trades, 30 par bloc, PF > 1,30 et net positif sous
  stress dans chaque bloc, DD < 10 %, sans dépendance au meilleur jour.
  Ne pas retoucher les seuils sur ce passé déjà examiné.

Seulement de la recherche. Aucun changement de la v0.1 Tokyo, du démo,
de ses **2 % partagés** ou de l'observateur. Pas de combinaison Tokyo + NY
si la branche NY ne tient pas seule.
