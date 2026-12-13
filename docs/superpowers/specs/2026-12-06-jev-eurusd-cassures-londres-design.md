# EUR/USD — tenue d'une cassure à l'ouverture de Londres

**Question :** à la première clôture M15 au-delà de la zone de nuit, Jev sait-il estimer la probabilité que la clôture reste du côté de la cassure **60 minutes plus tard** ? Privilégier cette prévision conditionnelle au lieu d'une nouvelle prévision de direction à toute heure, d'un filtre de confiance rétrospectif ou d'un test sur l'or. Ce lot ne mesure ni les sorties anticipées, ni la rentabilité ; FlyTrader, USD/CAD et l'or sont hors périmètre.

## Cas examiné

- `EURUSD.pro`, OHLC natifs Last OANDA TMS démo, en lecture seule. Tous les horaires de séance sont dans `Europe/London` ; stockage UTC et conversion explicite de l'horloge `Europe/Warsaw` du courtier. Geler les dates avant lecture des résultats : références du **5 janvier au 29 mars 2026 inclus** ; évaluation du **6 avril au 28 juin 2026 inclus** (12 semaines), jours ouvrés uniquement. Les dates peuvent avoir servi à d'autres études ; le nouvel événement n'est pas sélectionné sur leurs résultats.
- Zone de nuit : minimum des bas et maximum des hauts des 32 bougies M15 ouvertes entre `00:00` inclus et `08:00` exclus. Une zone vide, plate ou incomplète est inconnue. Geler la zone à 08 h. Premier signal : **première clôture strictement au-delà** d'une des bornes, à `08:15, …, 10:00` ; une seule par jour, une égalité n'est pas une cassure. En cas de trou avant le premier signal, ne pas lui substituer une cassure ultérieure. Sans cassure n'est pas un échec du signal.
- Issue : `1` si la clôture native à `signal + 60 min` est strictement au-delà de **la même borne, dans le même sens**, sinon `0`, y compris à égalité. Une réintégration temporaire ne suffit pas à rendre l'issue négative. Les OHLC M15 de la nuit, de la recherche du signal et du chemin jusqu'à échéance doivent être corroborés par trois M5 natives consécutives à un demi-pas courtier près ; le signe de l'issue doit aussi concorder en M5. Un signal à issue inconnue est exclu de tous les bras sans remplacement. Aucun chevauchement.

## Prévisions comparées

1. **Fréquence historique** : probabilité de tenue `(tenues + 1)/(cas + 2)`, calculée exclusivement sur la période des références.
2. **Distance** : dépassement absolu de la borne à la clôture du signal, divisé par la largeur de nuit. Deux groupes (`≤ médiane`, `> médiane`), médiane gelée sur l'entraînement. Estimation par groupe `(tenues_du_groupe + 10 × p_historique)/(cas_du_groupe + 10)` ; pas de seuil ajusté sur le test.
3. **Jev 1.14** : une seule question binaire sur la tenue, avec le sens et l'heure locale de la cassure, la largeur de nuit en points de base, les OHLC depuis 08 h jusqu'au signal exprimés par rapport à la borne et dans le sens de la cassure, et la seule fréquence historique comme ancre. Pas de date absolue, de prix absolu, de barre future, de calendrier ou de nouvelle. Version résolue `typesafe/jev-1.14-20261014`, routage TypeSafe seulement.

## Plafonds et décision

- Avant envoi : au moins **36 cas corroborés sur 8 semaines** dans chaque période, au moins **8 issues de chaque classe** dans la période des références, et groupes de distance d'au moins 8 cas chacun. Aucun déplacement des dates si la couverture est insuffisante.
- Une tentative par cas (au plus 60), puis au plus 12 renvois de requêtes strictement identiques (premier cas admissible de chaque semaine). Maximum **72 tentatives**, réserve unitaire **11 011 µUSD**, soit **792 792 µUSD** au plus. Sans retry ni fallback ; réserver avant chaque envoi. Arrêt sur modèle ou prix non conforme, ou trois échecs consécutifs. Les renvois ne comptent pas dans le score principal.
- Brier sur les cas communs, score plus bas = meilleur. Tester Jev face aux **deux** témoins ; par comparaison, exiger un gain absolu d'au moins **0,005** et une borne basse strictement positive à 95 % (5 000 rééchantillonnages de semaines, graine 23). Après réponses, exiger de nouveau 36 cas sur 8 semaines et 8 de chaque classe. Rapporter fréquences, couvertures, incertitude, coûts et stabilité des renvois séparément des scores. Si le seuil est franchi, un nouveau backtest Bid/Ask avec frais pourra être proposé, pas lancé automatiquement.
- Aucun ordre, changement de Jev/Auto-trade ou du moteur, déploiement, fusion ou push.
