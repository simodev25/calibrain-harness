# USD/JPY confirmé Nikkei : exploration des TP et SL

**But.** À la demande de l'utilisateur, mesurer si une protection et une
cible améliorent les sorties de la règle déjà testée, en conservant ses
**534 entrées** sans aucune annonce. C'est une exploration volontaire sur
des dates déjà vues, pas une validation hors échantillon indépendante.

## Protocole avant résultats

- Entrées 09:30 JST (bid/ask et délai d'origine), sens, dates et cotations
  identiques au [rejeu Nikkei](../../recherche/2026-12-23-usdjpy-tokyo-nikkei-confirmation.md).
  Sortie à **15 minutes après l'entrée** si TP ou SL non touché. Aucun
  nouveau signal, aucune seconde entrée, aucun ajustement des horaires.
- Grille : SL **5, 8, 12, 16, 20, 25 pips** ; TP **5, 8, 12, 16, 20, 30
  pips** (36 couples). Ajouter 12 témoins TP seul ou SL seul et le témoin
  d'origine sans TP/SL. Seuls les 36 couples sont candidats au classement
  principal. Aucun élargissement de la grille après résultats.
- Pour un achat, protections déclenchées au bid ; pour une vente, à l'ask.
  TP crédité au prix demandé, sans meilleur prix. SL : au premier tick au
  moins 100 ms après déclenchement, limité par l'heure de clôture ; retenir
  le moins bon prix entre le tick de déclenchement et celui d'exécution,
  donc pas d'amélioration de prix supposée. Si ni TP ni SL n'est déclenché
  avant la cotation de clôture du témoin, la clôture du témoin s'applique.
  Mesure en pips au bid/ask, puis stress supplémentaire fixe de 1,7 pip
  par trade ; pas d'EA ni de simulation de capital ou de carnet d'ordres.

## Sélection et contrôle

Classer sur **2023–2024**, d'abord sur la moyenne stressée de la moins
bonne des deux années, puis sur le net stressé cumulé, puis par distances
croissantes (SL, TP) pour départager. Rejouer le couple retenu sans le
réajuster sur **2025–octobre 2026**. Publier aussi les témoins, le meilleur
net bid/ask sans stress sur toutes les dates à titre de diagnostic **non validé**, et les
voisins immédiats horizontaux ou verticaux du couple sélectionné.

Un résultat ne justifie une suite que si le couple fait mieux que le
témoin sur **les deux blocs**, avec **net stressé positif et PF net > 1,30**
dans chacun ; au moins la moitié des voisins directs doivent eux aussi
rester positifs sous stress dans les deux blocs. Sinon, écarter la grille
sans la réoptimiser sur les mêmes dates. Même s'il passe, il faudra de
nouvelles données et une qualification du risque partagé avant tout robot.

Aucun ordre, aucun déploiement, aucun événement macro dans le modèle,
aucun changement sur `VigiePartage2`.
