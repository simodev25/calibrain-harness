# USD/JPY New York : retour à la moyenne et continuation écartés

**Décision : ne pas ajouter de branche NY.** Le retour à la moyenne fait
mieux que son inverse, mais son avantage ne tient ni au seuil de PF ni
à la surcharge de coûts, dans aucun des deux blocs.

| Testeur MT5, mêmes 258 signaux | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| Retour à la moyenne | 258 | +141,25 | 1,03 | 6,64 % | −943,32 |
| Continuation, sens opposé | 258 | −1 143,31 | 0,77 | 14,12 % | −2 183,25 |

| Bloc | Trades par passe | Retour : net / PF / stress | Continuation : net / PF / stress |
|---|---:|---:|---:|
| 2023–2024 | 136 | +123,74 / 1,05 / −436,17 | −524,15 / 0,81 / −1 089,00 |
| 2025–22/12/2026 | 122 | +17,51 / 1,01 / −507,16 | −619,16 / 0,72 / −1 094,25 |

Le meilleur trade du retour, le **7 août 2024**, vaut **+191,18 USD**.
Sans lui : **−49,93 USD, PF 0,99**. Ce diagnostic ne remplace pas le
résultat officiel. Les deux sens ont été testés sur les mêmes dates, les
mêmes cotations de décision et les mêmes scores, sans ordre refusé.

## Données et contrôle

Testeur isolé sur `USDJPY.pro`, période demandée du **01/01/2023 au
23/12/2026 exclu**, dernier tick joué le 22/12/2026 à 23:59:58 serveur.
285 599 539 ticks par passe, qualité affichée **99 % de ticks réels**,
10 000 USD fictifs. Signal à **10:30 New York**, écart d'au moins deux
écarts-types par rapport aux 16 clôtures M15 précédentes, traitement
séparé du DST Varsovie et New York. Stop 20 pips, pas de TP, sortie
après 60 minutes et risque nominal de 0,50 % dans le Testeur.

Les 258 signaux ont été rapprochés avec leurs sens opposés, les rapports,
les ordres, leur taille et les 516 clôtures. Pas de nouvelle optimisation
sur cette période déjà examinée, pas de combinaison Tokyo + NY, aucune
annonce ou mise en service. Les **2 % partagés** et la v0.1 Tokyo restent
inchangés.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-new-york-retour-moyenne-design.md).
Preuves locales : `usdjpy-ny-mean-HL62nF5w/result-eb1edvz4`
(`retour.htm`, `continuation.htm`, journaux, trades, `metrics.json`,
configuration, sources et empreintes des données).
