# USD/JPY New York : sensibilité de la sortie au SL, au TP et au timeout

**Décision : aucune sortie ne qualifie la stratégie.** La sortie après
30 minutes donne le meilleur net avec les coûts du Testeur ; le SL de
30 pips est le seul positif après la surcharge simulée, mais seulement
de **+6,06 USD sur presque quatre ans**. Toutes les variantes perdent
en 2025–décembre 2026 avant même la surcharge.

| Sortie (un seul changement) | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade | SL / TP / temps |
|---|---:|---:|---:|---:|---:|---:|
| Témoin : SL 20, sans TP, 60 min | 113 | +168,72 | 1,06 | 8,82 % | −322,13 | 37 / 0 / 76 |
| SL 10 pips | 112 | +443,74 | 1,11 | 13,08 % | −562,39 | 70 / 0 / 42 |
| SL 30 pips | 113 | +334,16 | 1,19 | 5,94 % | **+6,06** | 15 / 0 / 98 |
| TP 10 pips | 113 | −178,74 | 0,90 | 5,19 % | −652,37 | 28 / 63 / 22 |
| TP 20 pips | 113 | −215,41 | 0,91 | 7,15 % | −689,70 | 34 / 37 / 42 |
| Timeout 30 min | 113 | **+456,54** | 1,23 | 6,88 % | −40,10 | 22 / 0 / 91 |
| Timeout 90 min | 113 | −148,83 | 0,95 | 10,19 % | −627,21 | 48 / 0 / 65 |

| Sortie | 2023–2024 : trades / net / PF / stress | 2025–22/12/2026 : trades / net / PF / stress |
|---|---:|---:|
| Témoin | 42 / +491,54 / 1,55 / +312,80 | 71 / −322,82 / 0,81 / −634,93 |
| SL 10 | 41 / +588,01 / 1,39 / +230,39 | 71 / −144,27 / 0,94 / −792,78 |
| SL 30 | 42 / +548,99 / 1,91 / +428,47 | 71 / −214,83 / 0,82 / −422,41 |
| TP 10 | 42 / +124,03 / 1,22 / −51,33 | 71 / −302,77 / 0,75 / −601,04 |
| TP 20 | 42 / +201,44 / 1,26 / +26,35 | 71 / −416,85 / 0,73 / −716,05 |
| Timeout 30 | 42 / +606,86 / 1,98 / +429,04 | 71 / −150,32 / 0,89 / −469,15 |
| Timeout 90 | 42 / +321,68 / 1,29 / +147,61 | 71 / −470,51 / 0,73 / −774,83 |

Sans le meilleur jour (**6 septembre 2024** dans les deux cas), le
**SL 30** passe à **−175,56 USD** avec la surcharge et le **timeout 30**
à **−262,14 USD**. Mesurés en pips nets moyens, sans pondération par la
taille, ils donnent respectivement **+1,67** et **+1,58 pip par trade**
avant la surcharge, tous deux sous le seuil de 1,7 pip. Aucune passe
ne tient le PF > 1,30 et le net stressé positif sur chaque bloc.

## Données et rapprochement

Testeur MT5 isolé, sans optimisation ni signal d'annonce, données figées
du [témoin refuge](2026-12-24-usdjpy-new-york-us500-refuge.md). Les six
passes retrouvent ses **113 signaux** de vente à 10 h New York, les
**285 599 539 ticks** USD/JPY, la qualité affichée **99 % de ticks
réels** et le dernier tick au **22/12/2026 à 23:59:58 serveur**. Sur les
**677 trades** exécutés, tous les jours, prix et heures d'entrée
correspondent au témoin. Risque demandé 0,50 % en simulation ; un SL plus
court change le lot. La surcharge est hypothétique, appliquée à la
taille exécutée.

**SL 10 : une séance non exécutée**, le 6 janvier 2023. Bid **133,448**,
ask **133,548** : le spread de **10 pips** place le stop demandé au
niveau de l'ask. Le banc refuse l'entrée avant l'envoi. Sur les 112 dates
communes, le témoin donne **+220,84 USD** et **−265,81 USD** sous stress ;
le SL 10 reste inférieur sous stress et dépasse 10 % de DD d'équité.

Les journaux conservent les deux groupes de réaction du yen pour
diagnostic, sans filtrer les entrées. Aucun de ces réglages n'est
promu, ni combiné avec Tokyo Nikkei. Aucun ordre hors Testeur ni
modification du démo ou des **2 % partagés**. Il s'agit d'une comparaison
historique exploratoire, pas d'une validation indépendante ou FTMO.

[Protocole avant résultats](../superpowers/specs/2026-12-24-usdjpy-new-york-sl-tp-timeout-design.md).
Preuves locales : `usdjpy-ny-exits-I4thWwn2/result-7wykbv7c` (sources,
presets, rapports HTML, journaux, trades CSV, empreintes et `metrics.json`).
