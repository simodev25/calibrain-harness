# USD/JPY à Tokyo : H1 améliore H4, mais ne complète pas A après frais

**Décision : ne pas ajouter B-H1.** Passer à H1 change le sens sur 59
des 235 dates, réduit le drawdown, et ramène la branche près de zéro.
Le gain du sous-ensemble sans trade A ne résiste pas aux frais.

| Périmètre du Testeur MT5 | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| B-H4 seule | 235 | −963,93 | 0,73 | 11,60 % | −1 904,19 |
| **B-H1 seule** | **235** | **+6,85** | **1,00** | **7,28 %** | **−990,59** |
| B-H1, A n'a pas tradé | 108 | +113,14 | 1,08 | — | −346,06 |
| B-H1, A sans signal avec données disponibles | 104 | +49,15 | 1,04 | — | −393,00 |

Quatre jours durant lesquels A n'a pas pu décider correctement faute de
données apportent **+63,99 $** à B. Ils sont distingués d'une vraie
absence de signal. B-H1 gagne **+58,55 $** avant juillet et perd **−51,70 $**
de juillet à décembre ; sans le 3 août, le net total est **−24,61 $**.
Le sous-ensemble des jours sans A n'est pas une simulation d'A+B avec
taille composée sur un même compte.

Même période que B-H4, du **24/12/2025 au 22/12/2026 inclus**, mêmes
108 215 939 ticks USD/JPY et qualité **100 % ticks réels** affichée.
Seule la lecture du signal passe en H1 : EMA 20, dernière bougie fermée
à 13 h Tokyo, stop 20 pips, clôture à 15 h, risque nominal **0,50 %** dans
le Testeur. 37 stops exécutés, aucune entrée rejetée. Les rapports,
horaires H1, tailles et deux listes de dates ont été rapprochés. Pas de
nouvel ajustement ni de rejeu A+B ; aucun ordre hors Testeur ou changement
du démo et des **2 % partagés**.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-tokyo-h1-complement-design.md).
Preuves locales : `usdjpy-tokyo-h1-gcDLRo1M/result-z5f7y4h8` (`B.htm`,
`B.log`, `B-trades.csv`, `metrics.json`, `data.sha256`, `protocol.md`).
