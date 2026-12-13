# EUR/USD — cassures de Londres, reprise du pilote

**Le pilote s'arrête avant Jev.** L'historique de référence élargi franchit le seuil fixé, mais le nouveau lot réservé compte **34 cassures vérifiées**, soit deux de moins que les **36** requises. On n'a ni ajouté de dates après coup ni réutilisé le lot d'évaluation précédent.

| Période, heure de Londres | Jours ouvrés | Cassures vérifiées | Jours sans cassure | Semaines représentées | Toujours au-delà à +60 min |
|---|---:|---:|---:|---:|---:|
| Références, 5 janv.–5 juil. 2026 inclus | 130 | 72 | 58 | 26 | 37/72 (51,4 %) |
| Nouveau lot, 14 sept.–6 déc. 2026 inclus | 60 | **34** | 26 | 12 | 26/34 (76,5 %) |

Il ne manque pas de barres : **les 26 autres jours n'ont pas déclenché de signal** selon la règle. La reconstruction utilise uniquement le Last OANDA TMS démo, des clôtures M15 corroborées par trois M5 et des prix ramenés à la précision native en points courtier. Le taux de tenue est descriptif : l'issue demande de clôturer au-delà de la même borne dans le même sens à +60 min, pas d'y être resté en permanence. Ce taux ne mesure ni la capacité de Jev ni une stratégie de trading.

**0 appel Jev, 0 USD, aucun ordre.** L'import en lecture seule n'a modifié aucun réglage. Après import, le contrôle du terminal a confirmé le même compte démo, Jev 1.14 et Auto-trade activé. Le vérificateur hors ligne et une revue séparée reproduisent les cas et l'arrêt ; 777 tests Python réussis. Si la recherche est reprise plus tard, un lot réservé plus long, fixé avant lecture des données, réduit le risque de répéter le blocage ; ni le seuil ni ce lot ne sont modifiés ici.

[Protocole](../superpowers/specs/2026-12-06-jev-eurusd-cassures-londres-v2-design.md) · [Couverture et empreintes](../../data/analyses/2026-12-06-jev-eurusd-cassures-londres-v2/coverage.json) · [Vérificateur indépendant](../../data/analyses/2026-12-06-jev-eurusd-cassures-londres-v2/verify_v2.py).
