# EUR/USD — cassures de Londres : contrôle de couverture

**Le pilote Jev n'a pas été lancé.** Le lot réservé contenait 39 cassures vérifiables, mais la période utilisée pour établir les deux références n'en contenait que **30**, contre **36** requises avant tout appel. Le seuil et les dates n'ont pas été changés. Il n'y a donc aucun résultat sur les prévisions de Jev pour cette question.

| Période (heure de Londres, dates incluses) | Jours ouvrés | Cassures vérifiées | Sans cassure | Semaines avec cassure | Tenues à +60 min |
|---|---:|---:|---:|---:|---:|
| Références, 5 janv.–29 mars 2026 | 60 | **30** | 30 | 12 | 13/30 (43,3 %) |
| Évaluation, 6 avr.–28 juin 2026 | 60 | **39** | 21 | 12 | 23/39 (59,0 %) |

Une tenue signifie que le Last clôture strictement au-delà de la borne de nuit cassée, dans le même sens, exactement 60 minutes après le signal. Ce n'est pas l'absence de réintégration pendant l'heure. Les 69 cas ont été reconstruits à partir de barres natives OANDA TMS démo, M15 corroborées par M5 ; aucun jour n'a été classé inconnu par les contrôles. Le manque de cas en références provient des jours sans cassure selon la règle, pas d'un trou de cotations. Les 5 280 M15 et 15 840 M5 des deux périodes concordent avec les archives UTC antérieures. Le vérificateur hors ligne reproduit les décomptes et la décision d'arrêt ; 776 tests Python ont réussi.

La fréquence de référence lissée est de 43,75 %. Les deux groupes de distance comportent 15 cas chacun, mais ces valeurs n'ont pas servi à noter Jev : le seuil du nombre total de cas bloque l'étape d'envoi. Le taux de tenue de 59,0 % en évaluation est un constat descriptif sur le lot, pas une précision de modèle, une preuve de changement de régime ou un résultat de trading.

La revue a identifié un écart d'arrondi possible à l'égalité dans un cas synthétique. Un contrôle des 120 jours en points courtier entiers ne change ni le premier signal ni l'issue des cas observés. Avant de réutiliser le pilote sur d'autres dates, effectuer les comparaisons de prix en points entiers.

**Dépense : 0 USD.** Aucun appel Jev ni ordre ; même compte OANDA TMS démo, Jev 1.14 et Auto-trade activé avant et après les lectures. Pas de backtest d'exécution ni de changement des réglages. Si la piste est reprise, établir un nouveau protocole avec une fenêtre de référence plus longue et un autre lot réservé plutôt que d'abaisser le minimum sur ce lot observé.

[Protocole](../superpowers/specs/2026-12-06-jev-eurusd-cassures-londres-design.md) · [Décomptes et empreintes](../../data/analyses/2026-12-06-jev-eurusd-cassures-londres/coverage.json) · [Vérificateur hors ligne](../../data/analyses/2026-12-06-jev-eurusd-cassures-londres/verify_london.py).

Reproduction sans broker ni modèle depuis la racine : `.venv/bin/python data/analyses/2026-12-06-jev-eurusd-cassures-londres/verify_london.py`.
