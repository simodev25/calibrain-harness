# USD/JPY New York : le filtre « yen en retard » est écarté

**Décision : ne pas ajouter de branche NY.** Vendre USD/JPY après une
baisse de `US500.pro` fonctionne moins bien, par trade, quand USD/JPY
n'a pas encore baissé à 10 h New York. Les deux groupes finissent
négatifs avec la surcharge simulée et perdent dès les coûts du Testeur
sur le bloc 2025–2026.

| Testeur MT5 — ventes USD/JPY | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade | Pips nets/trade |
|---|---:|---:|---:|---:|---:|---:|
| Yen en retard (USD/JPY stable ou en hausse) | 44 | +58,41 | 1,06 | 4,06 % | −126,33 | +0,36 |
| Yen déjà réagi (USD/JPY en baisse) | 69 | +122,40 | 1,08 | 5,69 % | −175,39 | +0,69 |

| Bloc | Retard : trades / net / PF / stress | Déjà réagi : trades / net / PF / stress |
|---|---:|---:|
| 2023–2024 | 19 / +236,20 / 1,49 / +157,29 | 23 / +264,87 / 1,66 / +166,97 |
| 2025–22/12/2026 | 25 / −177,79 / 0,68 / −283,62 | 46 / −142,47 / 0,87 / −342,36 |

Sans son meilleur trade (**6 septembre 2024**, +280,61 USD), le groupe
en retard tombe à **−222,20 USD**, PF **0,79**. Sans son meilleur trade
(**10 janvier 2025**, +138,35 USD), le groupe déjà réagi tombe à
**−15,95 USD**, PF **0,99**. Chaque groupe manque le minimum de 100
trades et échoue au critère de rentabilité sous stress sur le second
bloc. Le passé est déjà examiné ; ce n'est pas une validation externe.

## Données et rapprochement

Même baisse US500 d'au moins **0,30 %** entre 09:30 et 10:00 New York
et mêmes fichiers figés que le [test refuge](2026-12-24-usdjpy-new-york-us500-refuge.md).
Le signe d'USD/JPY sur ces deux M15 closes définit le groupe ; zéro est
classé « retard ». Même entrée à 10 h, stop 20 pips, pas de TP, sortie
après une heure, 0,50 % de risque nominal, 10 000 USD fictifs. Période
du 01/01/2023 au 23/12/2026 exclu ; dernier tick au 22/12/2026 à
23:59:58 serveur, 285 599 539 ticks USD/JPY et 99 % de ticks réels selon
MT5 dans chaque passe. La surcharge de 1,7 pip est hypothétique,
appliquée après simulation à la taille exécutée.

Les **113 signaux** du témoin ont tous été classés et exécutés dans un
seul groupe, sans ordre refusé. Les heures et prix d'entrée et de sortie
et le type de clôture correspondent au témoin sur chaque date. Les lots
diffèrent selon l'équité propre à chaque passe. Aux lots du témoin, les
groupes retard / déjà réagi donnent respectivement **−139,22 USD** et
**−182,91 USD** sous stress : le verdict ne dépend pas de ce
redimensionnement. Ne pas additionner les deux courbes d'équité natives.

Pas de retouche du seuil après lecture, aucune annonce, aucune
combinaison Tokyo + NY. Aucun ordre hors Testeur ni changement de Tokyo
Nikkei v0.1, du démo ou des **2 % partagés**. Ce test n'est ni une mesure
de performance en démo ni une validation FTMO.

[Protocole avant résultats](../superpowers/specs/2026-12-24-usdjpy-new-york-reaction-retardee-design.md).
Preuves locales : `usdjpy-ny-reaction-U80b16uE/result-1fbjxl8i`
(`retard.htm`, `deja.htm`, journaux, trades, `metrics.json`, configuration,
sources et empreintes des données).
