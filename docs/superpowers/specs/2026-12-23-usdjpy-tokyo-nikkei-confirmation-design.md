# USD/JPY à Tokyo : confirmation par le Nikkei

**Question.** Le mouvement déjà observé du `JP225.pro` apporte-t-il quelque
chose au signal `USDJPY.pro` ? Un mouvement simultané ne démontre ni une
avance ni un gain. Pas de signal d'annonce, ni filtre d'actualité ou de
surprise macro. Le calendrier du démo reste en alerte seulement.

## Approche retenue

- **Témoin USD/JPY seul** : suivre le signe de sa variation de 09:15 à 09:30
  JST. Signe nul : abstention.
- **USD/JPY + Nikkei** : garder cette même opération lorsque le signe du
  `JP225.pro` de 09:15 à 09:30 JST est identique et non nul. Sinon, aucun
  trade. Le Nikkei est un CFD indiciel observé, jamais tradé par le modèle.
- Comparer les deux règles une fois, sans estimer un modèle, rechercher un
  horaire ou inverser le signe après avoir vu les résultats.

## Protocole avant résultats

- 01/01/2023 – 01/11/2026 exclu, jours bancaires japonais déjà définis pour
  l'[essai des prix ronds](2026-12-23-usdjpy-tokyo-prix-ronds-design.md).
  Ce sont des fenêtres déjà vues, pas une réserve indépendante.
- `JP225.pro` : variation du prix d'ouverture à la clôture sur les **15
  barres M1 consécutives**, de 09:15 jusqu'à celle ouverte à 09:29 incluse,
  volume de ticks positif. La dernière barre doit être clôturée avant que
  l'entrée ne soit possible. Pas de prolongement d'une valeur manquante.
  Pour USD/JPY : milieu de la première cote de 09:15 dans les 5 secondes,
  puis milieu de la dernière cote strictement avant 09:30, âgée d'au plus
  5 secondes. Utiliser uniquement des séances disposant des deux séries.
- Entrée au premier bid/ask à partir de **09:30:01** et au plus tard
  **09:30:05**, sortie au premier bid/ask au moins **15 minutes après cette
  entrée** (au plus 5 secondes d'attente). Achat à l'ask, vente au bid.
  Mesure en pips avant frais supplémentaires, puis stress de **+1,7 pip**
  par trade. Ni volume, ni stop, ni courbe d'équité : étude de signal.
- Même liste de jours dans les deux règles ; le modèle filtré vaut zéro
  les jours où il s'abstient. Publier la différence par jour (pas seulement
  par trade retenu) et les taux de co-mouvement et les corrélations avant
  et après l'ancre, à titre de diagnostic. Corrélation avancée ne veut pas
  dire causalité.

## Critères de présélection

Au moins **100 trades confirmés**, et 30 dans chaque bloc (2023–2024 et
2025–octobre 2026) ; pour le modèle confirmé, net et net stressé positifs
et PF > 1,30 dans chacun ; différence journalière nette positive sur les
deux blocs et intervalle bootstrap par semaine (95 %) de l'écart total
au-dessus de zéro. Documenter les jours candidats perdus. Si les critères
échouent, ne pas recycler les dates pour optimiser cette règle. En cas de
succès, il faudrait encore de nouvelles dates, un vrai modèle de risque,
puis une comparaison à **2 % de risque total**.

Export de données en lecture seule et calcul hors ligne ; pas d'EA, pas
d'ordre, pas d'action sur le terminal d'exécution ou ses trois robots.
