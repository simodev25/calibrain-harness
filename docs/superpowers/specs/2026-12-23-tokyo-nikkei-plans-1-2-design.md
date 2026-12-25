# Tokyo Nikkei : volatilité robuste et entrée limite

## Plan 1 — Volatilité durable

Reprendre le banc [volatilité D1](2026-12-23-tokyo-nikkei-regime-volatilite-design.md)
en remplaçant seulement l'estimateur. Sur 20 rendements logarithmiques de
clôtures D1 déjà acquises, utiliser la racine de `π/2 × moyenne des 19
produits de valeurs absolues adjacentes`. Ce proxy inspiré de la variation
bipuissance réduit le poids d'un saut isolé ; il ne prétend pas identifier
les annonces ni isoler exactement les sauts avec 20 observations D1.

Garder la médiane des 60 valeurs antérieures et le test strictement
supérieur. Deux passes natives appariées, témoin et filtre robuste, avec
les mêmes sources de courtier, entrées, stop de 20 pips, sortie 15 minutes
et lots que la passe v0.1 protégée. Comparer également au filtre d'écart-type
déjà vérifié. Mêmes critères que le [protocole initial](2026-12-23-tokyo-nikkei-regime-volatilite-design.md) ;
le 3 août est affiché avec et sans, jamais supprimé du résultat principal.

## Plan 2 — Prix limite, sans relance au marché

- Reprendre les signaux USD/JPY confirmés Nikkei, sans filtre de régime,
  sur la même fenêtre. Utiliser uniquement les jours du journal Python
  apparié dont les ticks bid/ask sont disponibles, jusqu'au 22/12/2026
  inclus. Si les deux modèles ne sont pas évaluables sur un jour de signal,
  le déclarer séparément : on n'impute pas un prix manquant.
- À la cote de décision, placer le niveau limite au **milieu du spread**,
  arrondi vers le bas pour un achat, vers le haut pour une vente (pas de
  0,001 JPY). Comparer au marché au premier tick au moins **100 ms** après
  la décision, avec une tolérance maximale de cinq secondes. La limite
  est active à partir de la décision +100 ms et expire exactement **30 s
  après activation**, borne exclue. Pas de remplacement ni de seconde
  tentative.
- Un achat limite n'est simulé que si l'**ask passe au moins un tick sous
  la limite**, une vente si le **bid passe au moins un tick au-dessus**.
  Exiger deux cotations distinctes toujours au-delà du niveau, séparées
  d'au moins 100 ms et d'au plus une seconde, sans retour intermédiaire.
  Créditer le niveau demandé, pas un prix plus favorable. Un simple
  contact ou un saut instantané ne suffit pas. C'est un proxy sur
  cotations, pas une preuve de remplissage ni de priorité dans la file.
- Mêmes sorties des deux côtés : stop 20 pips, pas de TP, sortie au premier
  prix exécutable 15 min après le remplissage, dans les cinq secondes.
  Pour le stop, 100 ms de délai simulé et pas d'amélioration du prix de
  déclenchement dans le calcul ; les gaps sont possibles. Un ordre limite
  non exécuté vaut zéro dans le résultat apparié. Évaluation en **pips à
  taille fixe** et sous stress de +1,7 pip par exécution, pas un DD de
  compte ni un test natif d'exécution des ordres en attente.

## Critères communs

Pas de nouveau réglage à partir de ces résultats. Plan 2 : exiger au moins
60 fills, 25 de chaque côté du 1er juillet, PF > 1,30 et net stressé
positif et supérieur au témoin à taille fixe, sans dépendance au meilleur
jour. Le Plan 1 garde en plus son critère sur le DD d'équité natif.
Fenêtre déjà vue : un résultat favorable resterait à confirmer sur de
nouvelles dates. Aucun ordre, signal d'annonce, changement de la v0.1 ou
du démo et de ses **2 % partagés**. Les futurs plans 3–5 ne sont pas lancés.
