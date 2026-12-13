# EUR/USD à une heure — Jev, signal inter-marché et FlyTrader

**Sur ce pilote, le signal USD/CAD améliore Jev ; aucun gain supplémentaire de FlyTrader n'est démontré.** Sur les mêmes 42 fenêtres, les probabilités de hausse d'EUR/USD sont plus justes en moyenne lorsque Jev reçoit le mouvement d'USD/CAD de l'heure écoulée. Les références simples obtiennent néanmoins de meilleurs scores sur ce lot.

## Comparaison appariée

Du 19 octobre au 4 décembre 2026 UTC, sept semaines, 42 créneaux fixes, **42/42 éligibles**. Un seul signal inter-marché est retenu, choisi sur la période de découverte : **USD/CAD, rendement des 60 dernières minutes**. L'or et le Brent ont été testés séparément ; ni l'un ni l'autre n'a passé le filtre de découverte. Cible : la clôture Last EUR/USD strictement plus haute 60 minutes plus tard ; 18 hausses sur 42. Brier plus bas = meilleur.

| Prévision | Brier ↓ | Exactitude | Probabilité moyenne |
|---|---:|---:|---:|
| Référence fréquence par heure | **0,24218** | 59,52 % | 46,20 % |
| Modèle local EUR/USD seul | 0,24369 | 59,52 % | 46,30 % |
| Jev B — + USD/CAD 1 h | **0,24798** | **57,14 %** | 44,81 % |
| Jev C — + USD/CAD + FlyTrader | 0,24937 | 54,76 % | 44,43 % |
| Jev A — EUR/USD seul | 0,25403 | 52,38 % | 45,88 % |

| Gain de Brier | Gain [IC 95 % par semaine] | Verdict |
|---|---:|---|
| B − A (inter-marché) | **+0,00605 [+0,00165 ; +0,01078]** | gain net |
| C − B (FlyTrader) | −0,00139 [−0,00890 ; +0,00657] | aucun apport |
| C − A | +0,00466 [−0,00461 ; +0,01338] | non concluant |
| B − fréquence par heure | −0,00579 [−0,01693 ; +0,00333] | Jev reste derrière |

Le gain de B sur A franchit le seuil fixé avant le test (≥ 36 fenêtres, ≥ 6 semaines, ≥ 8 issues par classe, gain ≥ 0,002 et borne basse strictement positive) : c'est un résultat **encourageant relativement à Jev seul**. Les scores observés de B et C restent derrière les deux références simples. Les intervalles de B et C contre la fréquence par heure incluent zéro ; ils ne démontrent pas non plus une infériorité certaine. Le pilote ne valide donc pas de supériorité sur les références simples.

## Ce que FlyTrader a fait

Le signal directionnel de FlyTrader (valence olfactive apprise par dopamine, moyenne de cinq graines) a été entraîné sur 605 contextes de découverte, figé, puis seulement lu sur le lot. Sa valence au test allait de **−0,18 à +0,08** et n'a pas amélioré le classement de Jev : C est légèrement pire que B et l'intervalle contient zéro. Cela prolonge les résultats précédents — ni la sortie, ni le classement de trades, ni maintenant la direction à une heure n'ont montré d'apport du circuit.

## Robustesse et limites

- **Stabilité des réponses de Jev :** sur les sept créneaux avec renvoi, la probabilité change en moyenne de **1,71 point** en valeur absolue à dossier identique (médiane 1,00 ; maximum 6,00), contre **2,71 points** lorsqu'on ajoute USD/CAD sur ces mêmes créneaux. Sur l'ensemble des 42 créneaux, l'écart absolu moyen entre A et B est de **1,74 point**. Ces variations de probabilité ne se comparent pas au gain de **0,00605 en score de Brier**, qui mesure une différence d'erreur. Sept renvois ne suffisent pas à séparer précisément l'effet du dossier de la variabilité du modèle.
- Aucune raison textuelle n'a été renvoyée par Jev : la question binaire ne produit qu'une probabilité, donc « raison principale » n'est pas exploitable. `has_reasons = 0`.
- Aucun chevauchement d'horizon, aucune fenêtre de remplacement, aucune barre imputée ; les 42 issues ont été recontrôlées sur les M5 natives et les 42 alignements M15/M5.
- Ce pilote est **rétrospectif** ; certaines dates ont servi à d'autres études, jamais à régler ces variantes. Intervalles descriptifs, sans correction de multiplicité. Aucune conclusion sur l'amplitude, les sorties, le P&L ou une mise en production.

[Protocole](../superpowers/specs/2026-12-06-jev-flytrader-intermarches-direction-design.md) · [Dossiers gelés](../../data/analyses/2026-12-06-jev-flytrader-intermarches-direction/frozen-panel.json) · [Sélection](../../data/analyses/2026-12-06-jev-flytrader-intermarches-direction/discovery.json) · [Scores](../../data/analyses/2026-12-06-jev-flytrader-intermarches-direction/scores.json) · [Vérificateur](../../data/analyses/2026-12-06-jev-flytrader-intermarches-direction/verify_pilot.py).

133/133 appels réussis, **4 332 µUSD confirmés (≈ 0,0043 USD)**, 0 incertain, plafond réservé 1 464 463 µUSD. Compte OANDA TMS démo, Jev 1.14 et Auto-trade inchangés avant et après. Vérification indépendante des dossiers, de l'ordre des appels, des coûts, des Brier et des intervalles. Aucun ordre ni changement de réglage.
