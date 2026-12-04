# Corrections du backtest Jev

Traiter les six défauts de la revue sans changer la stratégie live, ses réglages ou l'instance `8800`. Tester localement avec des données synthétiques ; pas d'appel payant ni de déploiement.

## Approches

Conserver la question réellement posée à Jev et nommer son score comme une prévision au prix de décision. Montrer séparément les résultats exécutables simulés après latence. L'alternative — reformuler la question pour prédire depuis une exécution future — changerait l'objet de l'évaluation et la comparabilité des anciens scores. La séparation est approuvée.

## Comportements attendus

- Contourner les seules bornes UTC ambiguës du bridge MT5 ; exclure les données impossibles à dater avec certitude et afficher l'incertitude plutôt que deviner l'heure. Une panne MT5 générique ne doit pas devenir une absence silencieuse de données.
- Un journal SQLite de backtest inutilisable désactive uniquement le backtest et ferme sa session HTTP.
- Un contrôle recouvrant une période précédemment explorée ne donne pas de verdict confirmatoire ; une reprise ne doit pas se considérer elle-même comme un run antérieur.
- Un segment non traité ou sans observation ne produit pas un zéro économique ; une stratégie observée restée à plat peut afficher `0.00 R`.
- Aperçu, lancement, appels et reprise restent liés au modèle et au plafond tarifaire du manifeste. Un nouvel aperçu suit le modèle sélectionné à chaud ; les anciens runs ne changent pas de modèle.
- Les hypothèses du score à la décision et du P&L après latence sont lisibles dans le rapport. Ne pas présenter le score comme une validation de l'exécution.
