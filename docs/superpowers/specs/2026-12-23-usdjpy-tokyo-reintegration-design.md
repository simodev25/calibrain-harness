# USD/JPY à Tokyo : essai de réintégration

**But.** Tester un quatrième modèle sur `USDJPY.pro`, qui intervient à Tokyo
et ne dépend pas d'une cassure de New York. C'est une présélection : aucun
robot installé, aucune modification du démo ni du garde des trois Forward.

## Approches

- Reprendre le clone GBP/USD : le test Tokyo précédent n'a pas ouvert de
  trade à cause du mécanisme Ghost. Ne pas reprendre ce moteur.
- Tester une seule règle de retour dans le range : c'est l'approche retenue.
  Les essais similaires sur EUR/CAD ont montré que les frais peuvent effacer
  le gain brut. Cette règle sur USD/JPY est une hypothèse, pas un avantage acquis.
- Ne pas ajouter de quatrième robot : c'est le témoin et le choix par défaut
  si l'essai ne passe pas.

## Règle figée avant résultats

- M15, horloge du Japon (`Asia/Tokyo`, UTC+9 toute l'année). Les trois
  bougies 09:00–09:45 définissent le haut et le bas. Une bougie de signal
  entièrement clôturée après ce range, au plus tard à 11:30, doit dépasser
  **un seul** bord d'au moins 1 pip puis clôturer à l'intérieur de la moitié
  de range repassée. Acheter après un dépassement bas ; vendre après un
  dépassement haut. Aucun signal sur une bougie incomplète.
- Entrer au premier tick de la bougie suivante (dans les cinq secondes) si
  le prix exécutable est encore dans cette moitié. Cible au milieu du range,
  stop à 1 pip au-delà de l'extrême de la bougie de signal. Un seul envoi
  admissible par jour ; sortie du reliquat au premier tick à partir de midi.
- Testeur isolé MT5, ticks OANDA, devise USD et dépôt fictif 10 000 $. Lots
  arrondis vers le bas via la perte au stop en USD ; cible nominale **0,50 %**
  par trade dans cet essai, notionnel limité à 10× le capital. Ce n'est pas
  une preuve d'exécution ou de garde à quatre robots. Délai simulé 100 ms.

## Lecture des résultats

Rejeu continu du 01/01/2023 au 01/11/2026 exclu, ventilé en 2023–2024 et
2025–octobre 2026. Quand des données ont servi à d'autres recherches, ne pas
appeler ces périodes indépendantes. Qualifier la qualité des ticks et
rapprocher les trades, les dates locales, les ordres et le P&L. Présenter les
frais natifs et le stress de **1,7 pip** supplémentaire aller-retour, en USD
au cours de sortie. Au moins 100 trades au total et 30 dans chaque bloc,
net et net stressé positifs dans les deux blocs, PF net > 1,30 dans chacun,
drawdown d'équité continu < 10 %. Si l'essai ne passe pas, ne pas optimiser
la même fenêtre ni présenter de rejeu portefeuille à quatre comme validé.

S'il passe, comparer ensuite les trois Forward seuls et avec USD/JPY à
**2 % au total**, à dates et coûts appariés, exposition et drawdown inclus.
Cette deuxième étude ne vaut ni validation sur démo ni validation FTMO.
