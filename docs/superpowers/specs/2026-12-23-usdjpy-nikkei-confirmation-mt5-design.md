# Confirmation Nikkei simple : test natif MT5 sur un an

**But.** Mesurer les ordres simulés et le drawdown d'équité en pourcentage
pour la [confirmation simple](../../recherche/2026-12-23-usdjpy-nikkei-confirmation-un-an.md).
Le rejeu Python précédent sert de contrôle du signal, pas d'objectif de
PF. Pas de double impulsion, d'annonce, d'optimisation ou de mise en service.

## Banc et variantes

- Testeur isolé `OANDATMS-MT5`, `USDJPY.pro`, mode **chaque tick basé sur
  les ticks réels**, du **24/12/2025 au 24/12/2026 exclu**, 10 000 USD
  fictifs, délai simulé 100 ms. L'instrument secondaire `JP225.pro` ne
  fournit que les quinze M1 clôturées 09:15–09:30 JST via `CopyRates` ; aucun
  ordre sur cet instrument, aucune prétention sur ses ticks anciens.
- Reprendre exactement le signal de 09:30 : USD/JPY et JP225 de même signe
  non nul ; prix de référence USD/JPY au milieu de la première cote dans
  les 5 secondes après 09:15 et de la dernière cote des 5 secondes avant
  09:30. Marché au premier tick entre 09:30:01 et 09:30:05, une seule
  entrée par jour bancaire japonais, sortie au premier tick après 15 min
  depuis le remplissage simulé. Pas de TP.
- **Témoin** : pas de stop réel dans le Testeur ; taille calculée comme si
  la distance au stop était de 20 pips. **Variante protégée** : même règle
  de taille, mais un stop natif de **20 pips** attaché à l'ordre. Cela
  distingue la mesure d'équité du témoin non protégé d'une version qui
  permet un calcul de risque initial. Dans les deux cas, taille arrondie
  vers le bas pour viser **0,50 % de l'équité** sur 20 pips au prix demandé,
  notionnel ≤10×. Dans le témoin ce n'est pas une limite de risque, et
  dans la variante un gap ou un écart de remplissage reste possible.
- Lire le profit factor, le net natif commissions/swap compris, le
  drawdown d'équité du Testeur et la sensibilité à **+1,7 pip** supplémentaire
  par trade exécuté (surcharge statique au lot constaté). Vérifier que les
  deux passes voient les mêmes signaux et rapprocher les écarts éventuels
  avec le rejeu Python ; séparer prix de cotation et prix d'exécution.

## Portée

Les mêmes dates ont déjà été vues ; aucun résultat ne vaut validation
indépendante ou FTMO. Pas d'ajout du quatrième EA, ni de changement du
plafond partagé. La seule cible susceptible de justifier un nouveau test
sur d'autres dates exige PF > 1,30, net stressé positif et DD d'équité
inférieur à 10 % dans ce test. Les deux binaires sont le même banc protégé
par `MQL_TESTER`, réglages de graphique et trading interdits hors du banc.
