# USD/JPY confirmé Nikkei : test natif MT5 sur l'année

**Décision : pas de mise en service.** La variante protégée franchit les
seuils de PF et de drawdown en base, mais perd avec la surcharge de coûts
et dépend d'un seul trade. Les deux passes sont dans le **Testeur MT5**,
pas sur le compte d'exécution.

| Sortie native | Trades | Net sur 10 000 USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| 15 min, sans stop (témoin) | 129 | +276,93 $ | 1,37 | 1,94 % | −268,79 $ |
| 15 min ou stop 20 pips | 129 | +262,65 $ | 1,34 | **2,08 %** | −282,32 $ |

- Même liste de 129 dates et même sens dans les deux passes. Un seul stop
  déclenché dans la variante protégée, le **12 février 2026**, à **−20 pips**.
  La taille vise **0,50 %** au prix demandé ; la plus grande estimation au
  stop recalculée au prix simulé d'exécution est **0,520 %**. La taille du
  témoin emploie la même référence de 20 pips mais il n'a pas de stop.
- Plus gros gain dans les deux passes : **+321,95 $ le 3 août 2026**.
  Sans ce trade, le protégé ressort à **−59,30 $**, PF **0,92**. Ce retrait
  est un diagnostic après coup, pas le résultat principal. La surcharge est
  appliquée aux lots constatés et n'est pas un coût observé chez OANDA.
- Période demandée : **24/12/2025 – 24/12/2026 exclu**. Dernier tick
  effectivement joué : **22/12/2026 23:59:58 serveur**. Le rejeu Python du
  23 décembre ne donnait de toute façon aucun signal confirmé. Rapports
  **100 % de ticks réels**, 108 215 939 ticks par passe ; le JP225 ne
  fournit que ses bougies M1 clôturées, sans ordre sur l'indice.
- Recoupement avec le [rejeu bid/ask annuel](2026-12-23-usdjpy-nikkei-confirmation-un-an.md) :
  les 128 dates et sens du rejeu se retrouvent dans MT5. Le 14 mai, le
  Testeur ferme au premier tick disponible vers 09:45:08 Tokyo, au-delà
  de la tolérance de 5 s du rejeu Python ; la perte supplémentaire est
  conservée. Sur les 128 dates communes, le témoin natif diffère de **+1,1
  pip** au total sous délai simulé de 100 ms.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-nikkei-confirmation-mt5-design.md).
Le banc compile avec zéro erreur ni avertissement et refuse le mode
graphique. Le rapprochement des ordres et deals confirme les deux soldes
finaux, les tailles et les 258 opérations clôturées. Fenêtre déjà vue,
pas de validation indépendante ni FTMO. Pas d'annonce, aucun ordre hors
Testeur, ni modification du démo ou des **2 % partagés**.

Preuves locales : `usdjpy-nikkei-mt5-lhGuTt3D/result-2u0o1_39`
(`temoin.htm`, `stop20.htm`, journaux, `metrics.json`, `*-trades.csv`,
empreintes des entrées historiques et fichiers `.ini`).
