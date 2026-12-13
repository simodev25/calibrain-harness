# Qualité des données et fournisseurs

Mesures: [MARKET_EVIDENCE.json](MARKET_EVIDENCE.json), [BASELINE_QUANT_EVIDENCE.json](BASELINE_QUANT_EVIDENCE.json). MT5 réel, confirmé `demo` + `read_only`, huit symboles exacts. Les constats ne s'appliquent pas à tout OANDA ni à des flux temps réel institutionnels.

| Classe / fournisseur | Mappings vérifiés | Résultat et restrictions |
|---|---|---|
| FX MT5 | EURUSD.pro, GBPUSD.pro, USDJPY.pro | Devises de paiement USD, USD, JPY ; `trade_calc_mode=0` pour ces trois FX, alors que le registre local étiquette par défaut CFD. Ne pas en déduire le contrat économique légal sans fiche broker. M15 376/375/376, H4 93 chacune sur les échantillons réels. |
| Métaux MT5 | GOLD.pro, SILVER.pro | Le broker décrit XAUUSD/XAGUSD Spot avec `trade_calc_mode=4`, contrats broker distincts ; 364 M15 / 90 H4 par instrument. Pas de métal réglé ni de conversion de volume réel. |
| Indices MT5 | US100.pro, US500.pro | Sous-jacents décrits par le broker comme futures E-mini CME, pas niveaux cash ; 364 M15 / 88 H4 par instrument. Pas de journal de rollover/ajustement. |
| Énergie MT5 | OILWTI.pro | Description WTI NYMEX Futures, CFD broker avec proxy documenté, 364 M15 / 90 H4 ; aucune preuve de série continue ajustée ni de non-négativité des prix sur d'autres crises. |
| Trésor américain | 2Y/10Y/30Y via XML Treasury | Exécuté : quotidien du 11/12/2026, 4,74/4,88/5,26 %, pente +14 bp ; publication inconnue, disponibilité au moment de récupération, non consommé par l'agent/modèle. Aucun remplacement intraday de FRED. |
| FRED/ALFRED, Bybit, Yahoo, OpenBB | Aucune alimentation XASSET testée | Aucun appel FRED/clé utilisée ; vérifier [conditions FRED](https://fred.stlouisfed.org/legal/#api) et droits tiers. Pas d'évaluation vintages/spot crypto/indicateurs de crédit ou volatilité. |

M15 : 4 jours, **2 947** barres en additionnant les compteurs, phase UTC zéro. H4 : 21 jours, **725** barres, **10800 secondes modulo 14400** pour tous. Les archives des trois campagnes ont 120 401 barres cumulées, zéro OHLC hors enveloppe et aucune durée non conforme dans le manifeste échantillonné. Zéro réinsertion incrémentale sur les huit symboles. Écarts entre volumes de barres = sessions et trous non qualifiables à partir de l'historique seul. La normalisation DST omet les plages ambiguës; la campagne H1 et le M15 d'archive traversent un changement de saison. La preuve n'établit ni calendrier férié complet ni classification d'interruptions.

La récupération tardive des archives ne donne pas les timestamps historiques de publication. La validation prospective exige la disponibilité réelle et n'admet pas ces backfills. Les checks anti-alias portent sur **symbole exact et espace broker**, pas sur deux véhicules financiers économiquement équivalents ni sur une vérification feed-to-feed. Pas de vérification exhaustive bid/ask intraday et coûts d'exécution. Aucune donnée macro n'est forward-fillée dans la recherche.
