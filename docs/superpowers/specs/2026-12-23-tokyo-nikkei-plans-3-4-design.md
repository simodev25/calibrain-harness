# Tokyo Nikkei : facteur dollar, taille et disponibilité CME

## Plan 3 — Confirmation corrigée du dollar

- Partir des 129 signaux natifs de la v0.1 protégée, du 24/12/2025 au
  22/12/2026, sans ajouter ou inverser une entrée. Sur EUR/USD et GBP/USD,
  lire le milieu bid/ask au dernier tick dans les cinq secondes précédant
  strictement **chacune** des bornes 09 h 15 et 09 h 30 Tokyo. À 09 h 30
  on ne lit donc aucune cotation postérieure à la fenêtre. Garder les
  deux ticks par borne à moins de deux secondes l'un de l'autre. Les
  bornes UTC sont calculées en heure du Japon, puis traduites dans le
  référentiel serveur d'OANDA.
- À partir du journal de la v0.1, noter `u = log(USDJPY_fin / USDJPY_début)`.
  Prendre `d = −(r_EURUSD + r_GBPUSD)/2` comme proxy élémentaire du mouvement
  du dollar, puis `résidu = u − d`. Ne conserver le signal Nikkei que si
  ce résidu a le même signe que le signal initial. Pas de coefficient
  appris ni de seuil optimisé. Les deux paires ont un facteur commun :
  ce proxy ne démontre ni causalité ni un facteur yen pur.
- Reprendre le P&L réel du journal du Testeur et ses lots observés sur
  les dates conservées ; les abstentions valent zéro. Témoin calculé sur
  les seules dates dont les cotations de contrôle sont exploitables.
  Déclarer explicitement les trous de données. Le résultat est une
  sélection appariée du journal, pas un nouveau backtest MT5 avec lots
  composés. Net, PF, nombre, stress +1,7 pip, résultat sans le meilleur
  jour ; aucun DD d'équité inféré de la sélection.

## Plan 4 — Réduire les lots, pas les signaux

- Banc MT5 de la v0.1 protégée, sur les mêmes données et même historique
  que le test de volatilité simple. Volatilité et médiane strictement
  identiques à ce [filtre D1](2026-12-23-tokyo-nikkei-regime-volatilite-design.md),
  et aucun filtre d'entrée supplémentaire dans ce plan.
- À chaque signal, multiplier le risque nominal de 0,50 % par
  `min(1, médiane / volatilité)` ; si volatilité et médiane sont nulles,
  le facteur vaut 1. Pas d'augmentation au-dessus de 0,50 %. Lots arrondis
  vers le bas, plafond de notionnel, prix, stop, sorties et délais
  inchangés. Donnée D1 non disponible : ne pas inventer de taille.
- Comparateurs : la v0.1 fixe à 0,50 %, dont l'historique exact et la parité
  ont déjà été vérifiés, et **une passe native à taille fixe d'exposition
  comparable**. Pour cette dernière, prendre la moyenne des facteurs du
  bras adaptatif sur tous les signaux, arrondie à 6 décimales. C'est un
  témoin rétrospectif de moindre exposition, pas une règle sélectionnée
  pour le futur. Vérifier également l'exposition réellement obtenue aux
  stops (ratio de la somme des risques par rapport aux équités), à ±5 %
  relatifs ou déclarer la comparaison non appariée. Afficher net, PF, DD
  d'équité, stress et dépendance au meilleur jour.

## Plan 5 — Étude de faisabilité seulement

Pas de substitut CFD ou de proxy improvisé pour le future yen. Exiger une
série **CME 6J** horodatée à résolution suffisante, avec métadonnées de
contrats et roulements, synchronisable avec OANDA. Sans cela, différer le
test. Ne pas acheter de données ni accéder à une source non autorisée.

Critères de poursuite : PF > 1,30, net stressé positif et amélioration
contre la référence pertinente, au moins 60 trades et 25 de chaque côté
du 1er juillet, sans dépendance au meilleur jour ; pour le plan 4, DD
d'équité inférieur à 10 % et meilleure performance sous stress que la
taille fixe comparable. Période déjà examinée, pas de test indépendant
ni de déploiement, et **2 % partagés** sur le démo inchangés.
