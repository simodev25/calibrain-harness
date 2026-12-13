# EUR/USD M15 — Jev 1.14 réagit-il aux marchés liés ?

**Résultat exploratoire : les probabilités bougent peu et aucun ajout ne montre une amélioration nette.** Le test compare le dossier « niveaux + volatilité » déjà archivé au même dossier augmenté des rendements des autres marchés. Aucun ordre, calendrier archivé, changement de réglages, de watchlist ou d’Auto-trade.

## Comparaison appariée

- Même cible `EURUSD.pro`, même modèle `typesafe/jev-1.14-20261014`, sept questions identiques, aucun miroir. Réemploi des fenêtres disjointes du 3 novembre au 21 décembre 2025 inclus ; horizons propres à chaque dossier (240 à 1 005 minutes), pas une prévision à 15 minutes. Prix Last du courtier OANDA TMS démo.
- Seul ajout : rendements logarithmiques 1 h et 4 h des M15 déjà clôturées, dernières clôtures âgées d’au plus 30 minutes, avec âge explicite. Une heure continue exigée ; 4 h inconnues si interrompues. `GOLD.pro` + `OILBRNT.pro` forment le bloc matières premières ; `USDCHF.pro` + `EURGBP.pro` le bloc Forex, sans combiner deux paires qui reconstituent algébriquement EUR/USD. Les horaires or/Brent limitent le lot commun à 15 fenêtres. Le lot V contre Forex seul compte 34 fenêtres. Sept témoins inchangés sont renvoyés, un par semaine, à la première date commune admissible. Les corrélations hors modèle ne servent pas à choisir les dossiers ou les fenêtres.
- Amplitude : franchir un stop symétrique avant échéance ; direction : Last final strictement supérieur au Last initial. Issues reconstruites sur des M1 continues. Brier inférieur = meilleur. Intervalles descriptifs par blocs hebdomadaires, 90 %, sans correction des comparaisons multiples.

| Dossier — mêmes 15 fenêtres | Variation absolue moyenne amplitude | Variation absolue moyenne direction | Brier amplitude | Brier direction |
|---|---:|---:|---:|---:|
| Jev V, sans ajout | — | — | 0,23111 | 0,28145 |
| + or et Brent | 1,33 pt | 0,80 pt | 0,22888 | 0,28453 |
| + USD/CHF et EUR/GBP | 1,40 pt | 0,87 pt | 0,23049 | 0,28027 |
| + les quatre | 1,33 pt | 0,67 pt | 0,22908 | 0,28311 |

Tous les intervalles de gain contre Jev V contiennent zéro. Le Brier d’amplitude des témoins sur ces 15 dates est de 0,22190 (historique) et 0,21800 (contexte sans Jev). L’or et le Brent sont testés ensemble : le test ne permet pas d’isoler l’effet de chacun. Sur les 34 fenêtres Forex, Brier amplitude **0,25198 → 0,25456**, direction **0,26333 → 0,26226**. L’écart absolu moyen est de 1,47 pt en amplitude et 0,68 pt en direction. À dossier identique, le renvoi varie déjà en moyenne de 0,86 pt (amplitude) et 0,71 pt (direction) sur les sept dates de contrôle. Les petites variations ne suffisent pas à établir un apport prédictif.

## Quels marchés bougent avec EUR/USD ?

Corrélations de Pearson sur heures UTC complètes, séparément par instrument, même heure puis une heure d’avance par rapport au rendement EUR/USD. Les échantillons diffèrent (688 à 824 heures), sans prix imputés.

| Marché | Même heure | Heure EUR/USD suivante |
|---|---:|---:|
| USD/CHF | −0,811 | +0,024 |
| GBP/USD | +0,708 | −0,035 |
| USD/JPY | −0,529 | −0,003 |
| EUR/JPY | +0,267 | −0,058 |
| Or | +0,200 | +0,031 |
| EUR/GBP | +0,097 | −0,020 |
| Brent | −0,041 | +0,020 |
| WTI | −0,038 | +0,018 |

Le dollar commun explique au moins une partie du mouvement simultané ; ces corrélations ne démontrent ni causalité, ni pouvoir d’anticipation, ni échec à d’autres horizons. GBP/USD, USD/JPY, EUR/JPY et WTI n’ont pas été envoyés à Jev.

**Décision : aucun ajout par défaut.** Les 71 appels ont réussi, pour **0,013232 USD**, sans réserve incertaine. Les requêtes, les labels, les scores, les intervalles, les coûts et les corrélations ont été recalculés ou vérifiés en lecture seule. [Scores détaillés](../../data/analyses/2026-12-05-jev-eurusd-intermarches/context-scores.json) · [Corrélations](../../data/analyses/2026-12-05-jev-eurusd-intermarches/hourly-correlations.json).
