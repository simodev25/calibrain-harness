# USD/JPY New York : retour à la moyenne contre continuation

**But.** Chercher une stratégie NY distincte de Tokyo Nikkei. Le clone
NY fondé sur la cassure n'avait pas tenu la surcharge de frais. La piste
retenue, inspirée de [LeBaron et Zhao](https://www.researchgate.net/publication/228692589_Foreign_exchange_reversals_in_New_York_time),
est de contrer un écart de prix. Suivre l'écart sur le **même signal**
sert de témoin. Il ne s'agit pas de reproduire leur règle horaire.

## Avant lecture des résultats

- `USDJPY.pro`, lundi à vendredi, à **10:30 New York** (`America/New_York`),
  avec conversion du serveur Varsovie et changements d'heure distincts.
  Aucun signal ni filtre d'annonce. Pas d'imputation si un prix manque.
- Référence : **16 clôtures M15** consécutives **de 06:30 à 10:15
  inclus**, soit les bougies ouvertes de 06:15 à 10:00. Comparer à la
  clôture de la bougie 10:15–10:30, exclue de la moyenne et de l'écart-type
  de référence (écart-type échantillonnal). Si `|z| < 2`, aucune entrée.
  Si `z ≥ 2`, retour = vente et continuation = achat ; si `z ≤ −2`,
  l'inverse. Aucune bougie en cours ni choix de sens après lecture.
- Premier tick entre **10:30:01 et 10:30:05 NY** au marché, même décision
  d'entrée pour les deux sens. Un seul trade par jour. Stop **20 pips**,
  aucun TP, fermeture au premier tick au moins **60 minutes après le
  remplissage** si le stop n'est pas touché. Risque demandé **0,50 %** de
  l'équité au stop, lots arrondis par défaut, notionnel ≤10×.
- Testeur isolé MT5 : **10 000 USD**, modèle ticks réels OANDA, délai
  simulé **100 ms**, période **01/01/2023–23/12/2026 exclu**. Rapporter
  les deux blocs **2023–2024** et **2025–22/12/2026** ; mêmes dates et
  mêmes modules de risque et de sortie pour les deux passes. Rapprocher
  le P&L, PF, DD d'équité, nombre de jours, sens inversés, meilleur jour
  et surcharge hypothétique de **1,7 pip** par trade à taille exécutée.

## Décision

Au moins **100 trades**, **30 par bloc**, **PF > 1,30** et **net stressé
positif** dans chacun, **DD d'équité < 10 %** sur la passe continue et
pas de dépendance au meilleur jour (diagnostic sans ce jour). Si le
retour et la continuation échouent, ne pas retoucher les seuils sur
ces fenêtres déjà utilisées. Pas de combinaison Tokyo + NY sans
nouvelle validation séparée et comparaison au même budget total.

Aucun déploiement, ordre hors Testeur ni changement de la v0.1 Tokyo,
du relevé programmé ou des **2 % partagés** sur le démo.
