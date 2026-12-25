# USD/JPY à Tokyo : les prix ronds ajoutent-ils un signal ?

**Hypothèse.** Une fois le niveau rond franchi, le prix pourrait poursuivre
dans le même sens, comme le suggère le mécanisme de concentration des stops
étudié par [Carol Osler](https://www.newyorkfed.org/research/staff_reports/sr125.html).
Le travail original ne mesure pas un gain net sur OANDA à Tokyo. Les ticks
OANDA ne permettent pas de voir les ordres stop sous-jacents.

## Approche retenue

Mesurer d'abord le mouvement **après** le franchissement, sans écrire d'EA
ni faire dépendre le résultat d'un stop ou d'un TP optimisé. Le témoin est
une grille décalée du même pas. L'abstention vaut zéro pip. Ni la
réintégration de range ni le fixing ne sont retestés.

## Règles figées avant résultats

- `USDJPY.pro`, ticks de cotation bid/ask OANDA en lecture seule, du
  01/01/2023 au 01/11/2026 exclu. Heures du Japon, mêmes jours ouvrés et
  calendrier bancaire que l'essai [après-fixing](2026-12-23-usdjpy-tokyo-post-fixing-design.md).
- Deux grilles espacées de 0,50 yen : prix ronds **.00/.50**, témoin
  **.23/.73**. De 09:00 jusqu'avant 11:40, utiliser le premier passage du
  milieu bid/ask dans une case adjacente de chaque grille. Les cases sont
  fermées à gauche ; traverser vers la case haute = achat, vers la basse =
  vente. Écarter le signal si le tick précédent a plus de cinq secondes ou
  si plus d'un seuil de la grille est sauté ; ne pas le remplacer par un
  signal ultérieur dans cette grille et cette journée.
- Entrée à la première cotation à partir d'une seconde après le signal
  (au plus tard cinq secondes après), sortie à la première cotation à partir
  de **15 minutes après l'entrée** (tolérance de cinq secondes). Achat à
  l'ask, vente au bid. Session exploitable si cotations observées dans les
  60 premières et dernières secondes. Aucun prix interpolé. Rapport en
  pips, avec le milieu comme diagnostic, le vrai bid/ask en base, et un
  stress de **+1,7 pip** aller-retour ; pas de courbe d'équité, lot ou
  affirmation sur les fills réels.
- Publier toutes les entrées valides de chaque grille et le résultat
  **apparié par date** lorsqu'elles ont toutes deux une entrée valide.
  Indiquer aussi le sous-ensemble de même sens et à au plus 30 minutes
  d'écart (diagnostic, pas un filtre de sélection). Ventiler 2023–2024 et
  2025–octobre 2026 ; ces dates ont déjà servi à d'autres recherches.

## Décision

Pour retenir une piste : au moins 100 dates appariées, au moins 30 dans
chaque bloc, prix ronds nets et nets stressés positifs et PF en pips > 1,30
sur les dates appariées de chaque bloc ; écart net prix rond moins témoin
positif dans les deux blocs et intervalle bootstrap par semaine (95 %) de
l'écart intégral au-dessus de zéro. Sinon, écarter cette règle sans
chercher une nouvelle grille, une autre sortie ou un autre seuil sur la
même fenêtre. Un résultat positif serait une présélection à confirmer sur
de nouvelles dates, pas un feu vert pour déployer.

Aucun ordre, aucun EA, aucun changement de `VigiePartage2`.
