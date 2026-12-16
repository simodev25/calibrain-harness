# ETH V1 — cassure de range en mode miroir

## Choix

Le nouveau signal entre dans la boucle ETH V1, **en simulation seulement**.
Remplacer immédiatement le planificateur d’ordres empêcherait de comparer
causalement les deux signaux. Retoucher les seuils des pivots conserverait
une géométrie dérivée de l’or. Le miroir compare la cassure ETH et les
pivots corrigés sur les mêmes cotations, sans changer l’exécuteur.

## Signal initial

- À chaque quart d’heure UTC, au premier tick frais des 10 premières
  secondes, utiliser exactement les 61 dernières minutes M1 closes et
  contiguës du bid, avec volume positif. Aucun créneau de rattrapage.
- Range = plus haut et plus bas des 60 dernières barres. `1R` = volatilité
  réalisée en prix ETH (RMS de 60 variations M1 de clôture × √15).
  Long au plus haut + 0,10 R ; short au plus bas − 0,10 R. Refuser une
  direction déjà franchie au tick d’activation.
- Confirmation sur les deux côtés du spread, via `EntryGate` : spread
  ≤ 0,10 R, nouvel échantillon après 500 ms, confirmation valable 2 s.
  Les quotes servent de mesure de microstructure, pas de carnet ni de
  volume réellement échangé.
- Sessions déclarées UTC `[00,08)`, `[08,13)`, `[13,21)`, `[21,24)` pour
  la ventilation à l’armement. Toutes restent actives. Aucun seuil
  sélectionné sur le P&L ; le risque est normalisé par la volatilité ETH
  connue à chaque décision, pas ajusté à un échantillon futur.

## Comparaison et activation

- Deux bras indépendants, une position simulée par bras, mêmes cotations,
  même confirmation, stop initial au niveau ±1 R, TP de secours +10 R,
  ou sortie à 15 min sur cotation exécutable. Spread inclus par
  construction, +1 pb aller-retour ; +2 pb en sensibilité hors ligne.
  Un trou de plus de 30 s n’est pas ponté. Les sorties non mesurées
  et les positions encore ouvertes ne valent pas zéro.
- `CTB_ETH_PILOT_SHADOW=1` active uniquement la simulation ; `=0` par
  défaut. Le test doit fonctionner même avec `CTB_ETH_PILOT_EXECUTION=0`.
  Le candidat n’a ni client MT5 ni voie de soumission. Aucun déploiement
  de ce lot, changement Auto-trade, ni accès au test prospectif figé.
- Première lecture sur archives déjà consultées, à titre exploratoire.
  Un verdict de performance nécessite ensuite une fenêtre indépendante
  préenregistrée, une couverture vérifiable et des coûts comparables.
