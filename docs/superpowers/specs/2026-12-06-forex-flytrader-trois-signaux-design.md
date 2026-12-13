# FlyTrader à trois signaux — test des sorties Forex

**Statut :** protocole validé avant lecture des résultats du nouveau lot. [Rapport du replay](../../recherche/2026-12-06-forex-flytrader-trois-signaux.md).

## Question et approche

À entrées identiques, les trois voies sensorielles de FlyTrader améliorent-elles les sorties au-delà d'une règle qui reçoit la même information ? Le précédent montage LC4/LPLC2 → DNp01 reproduisait un seuil simple. Refaire ce montage seul sur plus de dates ne répondrait pas à la question. L'autre piste, l'apprentissage par dopamine, est réservée à un test séparé. Ce test n'évalue ni la direction, ni l'amplitude, ni les probabilités TP/SL, ni les entrées de Jev.

## Lot et exécution

- **Lot réservé :** du **20 avril au 12 juillet 2026 inclus, UTC**, 12 semaines nouvelles pour cette série de replays de sorties. EUR/USD, GBP/USD, USD/JPY et USD/CAD (`.pro`). Ne pas prolonger ou déplacer la période en fonction des résultats ou de la couverture.
- Reprendre la règle multipaires existante : première cassure de 16 clôtures Last M15 antérieures entre 07:00 et 15:00 UTC par jour ouvré, même stop calculé à l'entrée, objectif à 1,5 R, échéance quatre heures. Aucune réentrée et aucun horizon qui se chevauche sur un symbole. Geler le manifeste des entrées avant le scoring des ticks.
- Uniquement des ticks Bid/Ask de l'OANDA TMS démo, après vérification de l'identité du compte. Même fill d'entrée, priorité stop/objectif, délai d'une seconde pour une sortie anticipée, et modèle de coûts identique au test multipaires : entrée 2 bp, stop 5 bp, sortie anticipée ou échéance 2 bp, objectif sans amélioration et commission explicite supposée nulle. Le spread figure déjà dans les ticks. Conserver les conditions précédentes de couverture (notamment trou > 60 s ou entrée/échéance non exécutable dans les 2 s) et exclure en commun, sans imputation.

## Ce qui varie entre les bras

À chaque clôture M15 suivant l'entrée, calculer trois intensités avec les seules données disponibles à cet instant. Les rendements sont signés dans le sens de la position ; `R` est la distance au stop initial. Quantifier au plus proche avec la même convention d'arrondi que le port FlyTrader.

| Entrée | Adaptation proposée au Forex |
|---|---|
| Danger `D` | Réutiliser exactement le danger antérieur (choc adverse M15 et perte latente), de 0 à 100 Hz par pas de 10. |
| Sucre `S` | `200 × clip((z − 0,8)/1,5, 0, 1)`, par pas de 50 Hz ; `z` est le rendement log favorable sur quatre M15, divisé par deux fois le RMS des 16 rendements M15 immédiatement antérieurs à ces quatre barres. Si ces barres sont lacunaires ou que le RMS vaut zéro, sucre désactivé et lacune comptée, sans reconstruire de rendement. |
| Amertume `B` | `200 × clip(pic_R − latent_R − 0,25, 0, 1)`, par pas de 50 Hz ; le pic démarre à zéro et n'est actualisé qu'aux clôtures évaluées, avec le dernier côté exécutable Bid/Ask connu avant chaque clôture. |

1. **Référence sans sortie anticipée :** stop, objectif ou échéance.
2. **FlyTrader danger seul :** ancienne table de réponses DNp01 (150 ms, lecture depuis 30 ms, DNp01 > 5 Hz). Conserver le seuil équivalent à 10 Hz comme contrôle d'identité du replay.
3. **Règle sans réseau à trois signaux :** sortir si `D ≥ 50` ou `B > S + 60`. Les seuils reprennent le réflexe direct précédent et l'écart de goût de FlyTrader à valence nulle. C'est un témoin fixe, pas une règle choisie d'après les résultats du lot.
4. **FlyTrader à trois signaux :** populations de `circuits.py` et simulateur intégral épinglés au commit `4ae5c12`. Appliquer les trois intensités ensemble, avec la convention de graine de `_motor`, 150 ms et lecture depuis 30 ms comme dans le bras danger seul. Reprendre les trois sorties innées, dans cet ordre : `DNp01 > 5 Hz`, puis `MDN > 5 Hz`, puis `MN9 == 0 et B > S + 60`. Pas de mémoire inter-décisions dans le réseau, ni d'odorat, dopamine, apprentissage ou règle de départ de parcelle. La conversion Forex est nouvelle : ce n'est pas le bot Solana complet.

Geler les 275 réponses possibles de la grille avant de lire les cotations du lot. Contrôler les populations, la réponse nulle sans entrée et la reproduction de l'ancien danger seul. Compter les changements de décision à danger identique, la route d'activation et la fréquence de chaque motif sur les chemins rejoués. Vérifier également si une règle simple `D ≥ d ou B − S > b` peut répliquer la grille entière : tester `d` de 0 à 110 par 10 et `b` de −250 à 250 par 50, couverture complète, sans ajustement sur un P&L. Une équivalence exacte n'est pas un gain attribuable au réseau.

## Lecture des résultats et limites

Rapporter séparément pour chaque paire la couverture, les sorties par motif, le net en R et les écarts appariés en R par entrée, avec des intervalles descriptifs à 95 % par semaine UTC (graine 23, 10 000 tirages). Le comparateur principal est la règle à trois signaux ; vérifier aussi les écarts au danger seul et au bras sans sortie anticipée. Le même stress de **+1 bp** s'applique à toutes les sorties anticipées de tous les bras, sans changer l'ordre des événements.

Un résultat est encourageant sur une paire seulement si au moins 40 entrées appariées couvrent huit semaines ou plus, si FlyTrader bat la règle à trois signaux et le danger seul avec un intervalle entièrement positif et un écart encore positif sous stress, et si FlyTrader fait au moins aussi bien que la référence sans sortie anticipée au coût nominal. Une piste transversale demande au moins trois paires qualifiées sans intervalle clairement négatif contre la règle à trois signaux sur la quatrième, ni équivalence exacte à la famille de seuils ci-dessus. Sinon conclure séparément sur la couverture, les changements de décision et l'absence de gain démontré. Un avantage relatif ne prouve ni la rentabilité absolue ni une performance de portefeuille.

Étude locale en lecture seule : ne placer aucun ordre et ne modifier ni Jev 1.14, ni Auto-trade, ni le moteur, ni les réglages MT5. Aucun appel de modèle, calendrier économique ou déploiement.
