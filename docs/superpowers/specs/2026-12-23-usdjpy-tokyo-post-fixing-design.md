# USD/JPY à Tokyo : essai après le fixing

**Hypothèse.** La demande de dollars autour du fixing bancaire de Tokyo
peut se dissiper après 09:55 JST. Le point de référence n'est pas un niveau
de prix accessible au robot. Krohn, Mueller et Whelan ([Journal of Finance,
2024](https://doi.org/10.1111/jofi.13306)) étudient des variations de prix
interbancaires sur des fenêtres plus larges ; cela ne valide ni ce créneau
précis ni son rendement exécutable chez OANDA.

## Approches

- Achat avant 09:55 : hypothèse plausible mais exposition pendant la dernière
  phase du fixing ; pas de test dans cet essai.
- **Retenu : vente après le fixing** et comparaison avec une vente à une
  autre heure, sur les mêmes dates. La règle de réintégration est écartée.
- Abstention : témoin économique (zéro gain, zéro risque). Ne rien déployer
  si la vente ne bat pas ce témoin et le contrôle horaire.

## Règles figées avant résultats

- `USDJPY.pro`, horloge du Japon, vente à 10:00 et sortie à 12:00 ; témoin
  indépendant vendu à 12:00 et sorti à 14:00. Une seule entrée par jour par
  passe, au premier tick dans les cinq secondes ; aucun signal de prix ni
  filtre appris. Pour les deux passes, jours du lundi au vendredi, hors jours
  fériés du [Cabinet Office japonais](https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html),
  2 et 3 janvier, et 31 décembre (fermeture bancaire).
- Stop à **20 pips** du bid demandé, pas de take-profit ; fermeture au premier
  tick à partir de l'heure limite si le stop n'a pas déjà été exécuté. Délai
  simulé 100 ms. Dépôt fictif 10 000 USD, dimensionnement nominal 0,50 % au
  stop par trade, notionnel limité à 10× l'équité, lots arrondis par défaut.
  Frais natifs du Testeur et stress de **1,7 pip** supplémentaire aller-retour
  à la taille du trade effectivement pris (stress non composé).
- Testeur isolé MT5, ticks OANDA du 01/01/2023 au 01/11/2026 exclu. Rapporter
  2023–2024 et 2025–octobre 2026 sans appeler ces dates indépendantes. Les
  mesures appariées utilisent seulement les jours avec une clôture dans les
  deux passes ; compter et expliquer les jours hors intersection.

## Décision

Exiger sur le candidat **PF > 1,30**, net positif et net stressé positif
dans chacun des deux blocs, **DD d'équité < 10 %** sur la passe continue,
au moins 100 trades au total et 30 par bloc. Vérifier aussi un avantage net
en pips sur le témoin horaire, dans chacun des deux blocs sur jours appariés
(le prix de sortie exécutable et le spread sont inclus). Un résultat qui
échoue ne déclenche ni optimisation des horaires ni test portefeuille.
Seule une piste admissible justifierait une étude supplémentaire à **2 %
total**, trois robots contre quatre, puis une observation hors échantillon.

Aucun déploiement, ordre hors Testeur, changement du garde ou du démo.
