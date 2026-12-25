# USD/JPY à Tokyo : la branche H4 n'améliore pas A

**Décision : ne pas ajouter B et ne pas simuler A+B.** La tendance H4 à
13 h perd seule et perd aussi sur les séances où la confirmation Nikkei A
n'a envoyé aucune entrée. Ce n'est pas un problème de cumul du risque.

| Périmètre du Testeur MT5 | Trades | Net USD | PF | Stress +1,7 pip/trade |
|---|---:|---:|---:|---:|
| A seule : confirmation Nikkei, stop 20 pips | 129 | +262,65 | 1,34 | −282,32 |
| **B seule : tendance H4, stop 20 pips** | **235** | **−963,93** | **0,73** | **−1 904,19** |
| B, quand A n'a pas tradé | 108 | −516,92 | 0,68 | −950,46 |
| B, quand A n'avait pas de signal exploitable malgré des données suffisantes | 104 | −579,40 | 0,64 | −996,63 |

Pour B, **DD d'équité 11,60 %**, 48 stops, perte sur les deux moitiés de
période et dans les deux sens (achats −492,83 $, ventes −471,10 $). Sur
les quatre séances où A manquait de données ou de cotation dans son
créneau, B gagne 62,48 $ ; cela ne compense pas la perte sur les autres
séances sans A. Le 3 août, B gagne 29,10 $ mais A a déjà pris un trade ;
cette opération B ne serait pas éligible à la combinaison. Sans cette
date, B seule reste à −993,03 $.

Rejeu 24/12/2025–22/12/2026 inclus, mêmes données USD/JPY qu'A (**100 % de
ticks réels**, 108 215 939 ticks), dépôt fictif 10 000 USD, délai simulé
100 ms, risque nominal 0,50 % au stop avant envoi. Entrées H4 calculées
sur bougies clôturées, un ordre simulé maximum par jour, six créneaux
d'entrée au-delà de la tolérance. Les dates, lots, ordres, stops et soldes
ont été rapprochés. Les sous-ensembles B sont des contributions à leur
taille observée, pas un portefeuille recomposé ni un constat sur démo.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-tokyo-h4-complement-design.md).
Le banc compile sans erreur ni avertissement, refuse le mode graphique,
n'utilise aucune annonce et n'a passé aucun ordre hors Testeur. Aucun
changement du démo ou des **2 % partagés**. Preuves locales :
`usdjpy-tokyo-h4-fZIJnc2X/result-484pmnvb` (`B.htm`, `B.log`,
`B-trades.csv`, `metrics.json`, `data.sha256`, `protocol.md`).
