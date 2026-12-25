# USD/JPY à Tokyo : M5 est moins bon que H1

**Décision : ne pas ajouter B-M5.** L'EMA 20 en M5 ne fait mieux ni que
H1 sur l'année ni que H1 sur les jours où A n'a pas tradé.

| Branche | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| B-H4 | 235 | −963,93 | 0,73 | 11,60 % | −1 904,19 |
| B-H1 | 235 | +6,85 | 1,00 | 7,28 % | −990,59 |
| **B-M5** | **235** | **−339,57** | **0,90** | **8,75 %** | **−1 279,40** |
| M5, A n'a pas tradé | 108 | −199,96 | 0,86 | — | −632,70 |
| M5, A sans signal avec données disponibles | 104 | −164,58 | 0,88 | — | −581,43 |

M5 et H1 partagent les mêmes 235 dates, dont 159 dans le même sens. M5
perd **755,81 $** avant juillet et gagne **416,24 $** de juillet à décembre.
Le gain sur le second bloc ne compense pas la perte du premier. Le
sous-ensemble des jours sans A n'est pas une simulation d'A+B.

Même période et données que H1 et H4 : du **24/12/2025 au 22/12/2026
inclus**, 108 215 939 ticks USD/JPY, qualité **100 % ticks réels** affichée.
Seule l'EMA 20 est lue en M5 au lieu de H1, sur deux valeurs clôturées ;
13 h–15 h Tokyo, stop 20 pips, pas de TP, 0,50 % nominal au prix demandé.
39 stops natifs et aucune entrée rejetée. Le diff du banc et le
rapprochement des dates, ordres et soldes confirment la comparaison. Pas
de rejeu A+B, d'annonce, d'ordre hors Testeur ni de modification des
**2 % partagés** sur le démo.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-tokyo-m5-complement-design.md).
Preuves locales : `usdjpy-tokyo-m5-aSfgM5Zt/result-tvcvhbav` (`B.htm`,
`B.log`, `B-trades.csv`, `metrics.json`, `data.sha256`, `protocol.md`).
