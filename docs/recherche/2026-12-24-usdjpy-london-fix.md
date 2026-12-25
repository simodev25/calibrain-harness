# USD/JPY : l'hypothèse du fixing de Londres est écartée

**Décision : ne pas ajouter de branche NY.** Vendre USD/JPY cinq minutes
après le fixing de Londres finit négative, et la vente témoin une heure
avant le fixing perd encore plus. L'effet documenté par Krohn, Mueller et
Whelan (*Foreign Exchange Fixings and Returns Around the Clock*, Journal
of Finance, 2024) ne laisse pas, à notre heure d'entrée et après nos
coûts, une marge exploitable.

| Testeur MT5 | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade | Pips nets/trade |
|---|---:|---:|---:|---:|---:|---:|
| **Vente à 16:05 London (après le fixing)** | 112 | −130,25 | 0,93 | 7,43 % | −591,36 | −0,50 |
| Vente à 15:05 London (témoin, avant le fixing) | 113 | −254,35 | 0,90 | 7,53 % | −733,61 | −0,98 |
| [Témoin refuge](2026-12-24-usdjpy-new-york-us500-refuge.md) à 10:00 NY (référence, autre logique) | 113 | +168,72 | 1,06 | 8,82 % | −322,13 | +0,57 |

| Bloc | Fix : trades / net / PF / stress | Avant : trades / net / PF / stress |
|---|---:|---:|
| 2023–2024 | 42 / −236,93 / 0,72 / −412,63 | 42 / +136,18 / 1,14 / −41,76 |
| 2025–22/12/2026 | 70 / +106,68 / 1,10 / −178,72 | 71 / −390,53 / 0,74 / −691,85 |

L'ordre des résultats va dans le sens de l'étude — vendre *après* le
fixing fait mieux que vendre *avant* — mais l'écart reste insuffisant :
les deux passes sont négatives nettes et négatives sous la surcharge
simulée. Sans son meilleur jour (**11 février 2026**, +160,41 USD), la
passe fix tombe à **−290,66 USD**. Aucun critère d'admission n'est
atteint.

## Données et rapprochement

Testeur MT5 isolé, données figées du [témoin refuge](2026-12-24-usdjpy-new-york-us500-refuge.md),
mêmes **1 037 journées observées**, **285 599 539 ticks** USD/JPY et
qualité affichée **99 % de ticks réels**. Le signal est identique aux
tests précédents : baisse `US500.pro` d'au moins **0,30 %** entre 09:30
et 10:00 New York, stop 20 pips, pas de TP, sortie après une heure,
risque nominal 0,50 %, 10 000 USD fictifs, aucune annonce utilisée. Seul
l'horloge d'entrée change : **16:05 London** et **15:05 London**, ancre
stable toute l'année côté serveur (17:05 / 16:05 heure du courtier) car
Londres et Varsovie basculent l'heure d'été la même semaine — un
amendement du protocole, documenté avant exécution, a déplacé le témoin
initialement prévu à 14:05 London, qui tombait avant l'ouverture
américaine.

Chaque passe retrouve les **113 décisions** du témoin avec les mêmes
valeurs du choc ; toutes les entrées se font dans les cinq secondes
après l'ancre, au bid, avec le stop demandé à **bid + 20 pips**, et les
chaînes de solde se rapprochent au cent près. La passe fix manque une
séance (**15 décembre 2025**) : aucun tick dans la fenêtre d'entrée de
cinq secondes ; 112 trades exécutés. Le témoin refuge donne sur ces
mêmes jours **+220,30 USD** (−266,17 sous stress) : l'écart vient de
l'heure d'entrée, pas de jours différents.

Un premier lancement a été invalidé avant analyse : une erreur de
conversion secondes/millisecondes rejetait chaque journée, puis un
renommage mal cadré inversait le sens des ordres ; les deux défauts ont
été corrigés et les passes relancées sur un banc propre. Aucune
optimisation des heures après lecture ; les trois horaires testés
(15:05, 16:05, 10:00 New York) partagent les mêmes dates.

Pas de promotion, pas de combinaison Tokyo + NY, aucun ordre hors
Testeur, aucune modification de Tokyo Nikkei v0.1, du démo ou des
**2 % partagés**. Recherche historique exploratoire : ni validation
indépendante ni validation FTMO.

[Protocole avant résultats](../superpowers/specs/2026-12-24-usdjpy-london-fix.md).
Preuves locales : `usdjpy-london-fix-ewtxNfz7/result-163z7ukf` (sources,
presets, rapports HTML, journaux, trades CSV, empreintes et `metrics.json`).
