# EUR/USD à une heure — confirmation du signal USD/CAD

**Le gain du pilote ne se reproduit pas.** Sur 120 fenêtres neuves, ajouter USD/CAD à une heure au dossier EUR/USD de Jev n'améliore plus la prévision de façon convaincante : le gain face à Jev seul tombe à **+0,0007** et son intervalle contient zéro. Cette piste est arrêtée.

## Comparaison appariée

Du 5 janvier au 30 mars 2026 UTC, 12 semaines, 120 créneaux fixes, **120/120 éligibles**, 54 hausses (45 %). Références entraînées sur une fenêtre antérieure séparée (1er septembre 2025–5 janvier 2026). Brier plus bas = meilleur.

| Prévision | Brier ↓ | Exactitude | Probabilité moyenne |
|---|---:|---:|---:|
| Référence fréquence par heure | **0,24815** | 53,33 % | 47,22 % |
| Jev B — + USD/CAD 1 h | 0,25071 | 52,50 % | 46,73 % |
| Jev A — EUR/USD seul | 0,25140 | 54,17 % | 47,87 % |
| Modèle local EUR/USD seul | 0,25418 | 49,17 % | 46,99 % |

| Gain de Brier | Gain [IC 95 % par semaine] | Verdict |
|---|---:|---|
| B − A (inter-marché) | +0,00068 [−0,00434 ; +0,00544] | non reproduit |
| B − fréquence par heure | −0,00257 [−0,01155 ; +0,00673] | Jev derrière |
| B − modèle local | +0,00347 [−0,01205 ; +0,01926] | non concluant |

Aucune comparaison ne franchit son seuil. Le critère primaire (B − A ≥ 0,002 et borne basse > 0) échoue, et B reste derrière la référence de fréquence par heure. **Décision : ne pas retenir le signal USD/CAD et ne pas lancer de backtest de trading.**

## Ce que cela signifie

Le pilote d'octobre–décembre montrait un gain net de **+0,00605** sur 42 fenêtres ; ici, sur 120 fenêtres, il tombe à **+0,00068** avec un intervalle large. Le résultat antérieur était donc vraisemblablement en partie du bruit, ce que laissait déjà craindre la variabilité des renvois identiques de Jev (≈ 1,7 point de probabilité au pilote). Cette confirmation ne reproduit ni le gain inter-marché, ni un avantage de FlyTrader, ni une supériorité de Jev sur les références simples.

## Robustesse et limites

- **Stabilité des renvois :** 12 renvois identiques du dossier A ; écart absolu moyen **1,00 point**, médiane 1,00, maximum 3,00. Le bruit de renvoi (1 point) dépasse le gain mesuré (0,07 point), ce qui interdit de conclure à un effet du dossier.
- 120/120 issues recontrôlées sur les M5 natives ; aucun chevauchement d'horizon ; aucune barre imputée ; aucune fenêtre de remplacement.
- Étude **rétrospective** ; certaines dates ont pu servir à d'autres tâches, jamais à régler ces variantes. Intervalles descriptifs, sans correction de multiplicité. Aucune conclusion sur l'amplitude, les sorties ou le P&L.

[Protocole](../superpowers/specs/2026-12-06-jev-usdcad-direction-confirmation-design.md) · [Panneau gelé](../../data/analyses/2026-12-06-jev-usdcad-direction-confirmation/frozen-panel.json) · [Références](../../data/analyses/2026-12-06-jev-usdcad-direction-confirmation/reference.json) · [Scores](../../data/analyses/2026-12-06-jev-usdcad-direction-confirmation/scores.json) · [Vérificateur](../../data/analyses/2026-12-06-jev-usdcad-direction-confirmation/verify_confirm.py).

252/252 appels réussis, **7 885 µUSD confirmés (≈ 0,0079 USD)**, 0 incertain, plafond réservé 2 774 772 µUSD. Compte OANDA TMS démo, Jev 1.14 et Auto-trade inchangés avant et après. Vérification indépendante des dossiers, de l'ordre des appels, des coûts, des Brier et des intervalles. Aucun ordre ni changement de réglage.
