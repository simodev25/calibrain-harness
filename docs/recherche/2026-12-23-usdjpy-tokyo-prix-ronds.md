# USD/JPY à Tokyo : les prix ronds ne passent pas le filtre

**Décision : ne pas développer d'EA à partir de cette règle.** La
continuation après les niveaux .00/.50 fait mieux que le témoin .23/.73,
mais elle gagne trop peu après le spread et l'écart n'est pas établi par
l'intervalle de confiance.

| Bloc | Dates appariées | Prix ronds, pips nets | Témoin, pips nets | Écart, pip/date | PF ronds |
|---|---:|---:|---:|---:|---:|
| 2023–2024 | 257 | −129,9 | −148,2 | +0,07 | 0,90 |
| 2025–octobre 2026 | 251 | +198,8 | −70,7 | +1,07 | 1,17 |
| Total | 508 | +68,9 | −218,9 | +0,57 | 1,03 |

- Après le bid/ask, la moyenne des prix ronds est **+0,14 pip** par
  opération appariée, avant glissement ou frais supplémentaires. Le
  bid/ask absorbe 286,1 des 355,0 pips bruts au milieu. Avec **+1,7 pip**
  de coût supplémentaire, les prix ronds donnent **−794,7 pips**.
- Intervalle à 95 % de l'écart apparié, bootstrap par semaine : **−1,12 à
  +2,32 pips** par date (10 000 réplications, 177 semaines). Il contient
  zéro. Même sens et moins de 30 minutes d'écart : +1,00 pip sur seulement
  91 dates, avec un signe inversé entre les deux blocs ; simple diagnostic.
- Sans appariement : **678** passages ronds exécutables et **+34,4 pips**
  nets au total ; **696** témoins et **−528,8 pips**. Ni les seules dates
  propres à une grille ni le diagnostic ne remplacent le test principal.

Rejeu Python sans ordre, **20 191 595 cotations bid/ask** pour 935 séances
ouvrées sur `USDJPY.pro`, de janvier 2023 à octobre 2026. Quatre séances
ne satisfont pas la couverture imposée ; les autres exclusions sont
ventilées dans `coverage.csv`. Une seconde lecture des cotations rapproche
les 1 374 opérations, tous les motifs d'exclusion et le résultat apparié.
Six tests synthétiques encadrent les limites horaires, la fraîcheur des
prix, le premier passage et la tarification bid/ask. Pas de drawdown :
c'est un test de signal, sans taille ni stop, pas un backtest de robot et
pas une observation indépendante sur des dates vierges.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-tokyo-prix-ronds-design.md).
Preuves locales : `usdjpy-tokyo-round-xGVM3uOy/result-y0resddd` (cotations et
empreintes, `metrics.json`, `trades.csv`, `paired.csv`, `coverage.csv`).
Aucun changement du démo ou des trois Forward.
