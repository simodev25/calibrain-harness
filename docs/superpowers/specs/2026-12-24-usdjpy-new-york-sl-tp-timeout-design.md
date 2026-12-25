# USD/JPY New York : sensibilité au SL, au TP et à la durée maximale

**Question :** une autre sortie améliore-t-elle la vente USD/JPY sur le
même choc US500 ? Comparer dans le Testeur MT5 un seul changement à la
fois, plutôt que chercher la meilleure combinaison sur des dates déjà
examinées. Le [témoin refuge](../../recherche/2026-12-24-usdjpy-new-york-us500-refuge.md)
reste le test de référence ; les catégories « yen en retard » et « yen
déjà réagi » sont conservées pour les diagnostics, pas pour l'admission.

| Passe | SL (pips) | TP (pips) | Sortie au plus tard après le remplissage |
|---|---:|---:|---:|
| Témoin archivé | 20 | Aucun | 60 min |
| `sl10` | 10 | Aucun | 60 min |
| `sl30` | 30 | Aucun | 60 min |
| `tp10` | 20 | 10 | 60 min |
| `tp20` | 20 | 20 | 60 min |
| `time30` | 20 | Aucun | 30 min |
| `time90` | 20 | Aucun | 90 min |

- [x] Figer les six passes, les données du témoin et leurs entrées : même
  baisse US500 ≥ 0,30 % de 09:30 à 10:00 New York, même vente à 10:00:01–05,
  même période 01/01/2023–23/12/2026 exclu et délai de 100 ms. Le SL et
  le TP sont demandés à partir du bid de décision, comme le SL témoin.
- [x] Éprouver le calcul des protections de la vente et du délai depuis
  le remplissage, puis lancer les six passes natives sans optimisation.
- [x] Rapprocher 113 décisions attendues par passe, dates exécutées, prix
  d'entrée, protections, motifs de sortie et P&L ; signaler tout refus
  et ne comparer que sur une base appariée. Le DD d'équité vient du
  rapport total MT5, pas des sélections par groupe.
- [x] Publier net, PF, DD, sorties SL/TP/temps, stress +1,7 pip/trade
  et résultats des deux blocs, hors meilleur jour en diagnostic.

Compte fictif 10 000 USD, risque nominal demandé 0,50 % au stop et
lots arrondis vers le bas. Un nouveau SL peut modifier la taille ; le
net en pips par trade montrera l'effet des sorties indépendamment du lot.
Toutes les dates sont déjà vues : aucun réglage retenu ni nouveau robot
sur ce seul test. Aucun ordre hors Testeur, pas de signal d'annonce, ni
modification de Tokyo, du démo ou des **2 % partagés**.
