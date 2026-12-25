# USD/JPY à Tokyo : la réintégration est écartée

**Décision : ne pas ajouter ce modèle aux trois Forward.** La réintégration
après une fausse cassure est négative sur les deux blocs, dès les coûts
natifs du Testeur et avant toute surcharge. Verdict sur cette règle,
pas sur le symbole ou la séance.

| Bloc | Trades | Net USD | PF | Net USD avec surcharge de 1,7 pip |
|---|---:|---:|---:|---:|
| 2023–2024 | 344 | −1 423,22 | 0,77 | −4 168,90 |
| 2025–octobre 2026 | 324 | −878,86 | 0,82 | −3 054,34 |
| Total | 668 | −2 302,08 | 0,79 | −7 223,24 |

Drawdown d'équité continu : **25,35 %**. Environ 53 % des trades gagnent,
mais le gain moyen (**25,24 $**) est inférieur à la perte moyenne
(**35,71 $**). Les achats et les ventes sont tous deux négatifs. Le stress
débite 1,7 pip de chaque résultat aux tailles observées, sans redimensionner
une nouvelle courbe. Il ne faut pas le lire comme un scénario composé.

Testeur MT5 isolé, `USDJPY.pro` M15, 01/01/2023–01/11/2026 exclu,
10 000 USD, 0,50 % nominal au stop avant envoi, délai simulé 100 ms,
267 573 628 ticks et qualité affichée **99 % de ticks réels**. Aucun rejet
d'envoi ni erreur de clôture horaire. Une vente a été exécutée au prix de sa
cible après le délai et s'est refermée à ce même prix ; son P&L nul reste
dans le total. La perte au stop estimée sur le prix d'exécution atteint
0,553 % pour un trade : le 0,50 % est un dimensionnement sur le prix demandé,
pas un plafond réalisé ni le garde des Forward. Aucune mise en service,
aucun ordre hors Testeur, aucun changement de `VigiePartage2`.

Les trades, heures de Tokyo, tailles appariées, protections et solde du
rapport ont été rapprochés. Pas de rejeu à quatre robots ni de validation
FTMO. Les fenêtres ont déjà servi à d'autres recherches. Le
[protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-tokyo-reintegration-design.md)
n'a pas changé durant l'essai.

Preuves locales : `usdjpy-tokyo-reintegration-GDaEow4x` dans le dossier
temporaire OpenCode. `TokyoReintegrationLab.mq5`, `run.py` et `verify.py` à
la racine ; `result-65eek8l0/{protocol.md,tester.ini,report.htm,metrics.json,trades.csv,tester-journal.log}`.
