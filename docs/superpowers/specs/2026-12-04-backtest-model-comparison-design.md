# Banc de comparaison de modèles sur un replay MT5

## But

Utiliser le replay EURUSD.pro en M15 comme terrain commun : sélectionner un run déjà enregistré, essayer plusieurs modèles sans modifier ce run, comparer chacun à Jev puis, dans une seconde expérience, spécialiser le candidat retenu uniquement sur EURUSD. Le banc doit accepter de nouveaux candidats par adaptateur, sans figer la compétition autour de Laya.

## Point de départ vérifié

Le run EURUSD.pro M15 `10662e9f` contient les prix figés, un état et les questions pour chacun des 480 instants, ainsi que 480 réponses réussies de Jev 1.14. Dans ce run, 191 décisions permettent de comparer les probabilités des deux brackets à une issue mesurée et à la référence historique. Le rapport retient seulement 3 fenêtres évaluables sans chevauchement. C’est un jeu de départ pour vérifier la méthode, pas un test final indépendant. Le backtest servi par `ctb/backtest/runtime.py` ne connaît aujourd’hui que les fournisseurs tarifés Jev 1.13 et 1.14. Le lecteur du graphique n’exécute pas de modèle.

## Approche proposée

Ajouter un banc de comparaison **de simulation** adossé aux données du run source. Il distingue le moteur de marché, les modèles candidats et la restitution des résultats. Changer simplement le modèle au niveau du terminal mélangerait l’expérience et la configuration en service. Dupliquer le run de Jev en remplaçant seulement les résultats des trades ignorerait les opportunités qu’un autre modèle aurait prises.

- Jev de référence : réutiliser ses réponses enregistrées ; aucune nouvelle requête Jev pour ces décisions. Un autre modèle produit ses propres réponses. Mettre ces réponses en cache par identité/révision du modèle, version d’adaptateur, état et questions ; ne pas réutiliser une réponse d’un autre modèle.
- Entrées : les mêmes instants et les informations disponibles à l’instant de décision. Aucun résultat futur, aucune réponse de Jev dans l’entrée du candidat. Documenter les projections d’entrée nécessaires, les troncatures et les sorties non prises en charge.
- Sorties : commencer par les probabilités `target_first`, `stop_first`, `neither` pour un long et un short avec le même stop, objectif et horizon. Pour parler de remplacement complet, exiger aussi les autres sorties consommées par la stratégie. Un modèle limité à la direction peut être comparé sur cette tâche, pas présenté comme remplaçant complet. Séparer abstention, erreur et résultat historique inconnu.
- Exécution : chaque candidat part sans position et rejoue sa propre suite de trades. Même politique et mêmes hypothèses de risque, spread, frais, glissement et données manquantes ; fixer une convention de latence identique pour isoler la qualité prédictive et mesurer séparément la latence réelle. Le run et le rapport d’origine restent intacts.
- Rapport par modèle et instrument : score de Brier face à Jev et aux fréquences historiques, couverture/abstentions/erreurs, fenêtres indépendantes évaluables, P&L net en R, drawdown, nombre de clôtures et résultats inconnus, coût et latence. L’abstention totale ne démontre ni rentabilité ni supériorité prédictive.

## Deux expériences distinctes

1. **Modèles sans spécialisation EURUSD.** Commencer par Laya classique et Vega, tout en permettant d’autres candidats. Comparer les résultats sur des instants EURUSD appariés et rendre visibles les différences de couverture. Une fois la présélection faite, confirmer sur une autre période EURUSD restée à l’écart de la sélection.
2. **Spécialisation EURUSD uniquement.** Comparer le candidat sélectionné dans sa version d’origine puis entraîné sur EURUSD. Utiliser uniquement des résultats de marché mesurables dont l’horizon est échu avant la date de coupure ; séparer chronologiquement entraînement, calibration et évaluation finale, en purgeant les horizons qui se chevauchent entre périodes. Garder Jev et les fréquences historiques comme références, et autoriser un verdict « insuffisant ».

Premier lot demandé : ajouter un sélecteur **Replay forecast model** dans le run EURUSD.pro M15. Il affiche les probabilités des deux brackets pour la dernière décision visible au curseur : réponse Jev enregistrée ou prédiction locale de Laya classique. Le choix ne réattribue pas les trades ou le P&L du run à Laya. L’entraînement et le rapport de performance comparée sont des lots ultérieurs.
