# Tokyo Nikkei v0.1 : un seul filtre de volatilité

**Hypothèse.** La confirmation Nikkei pourrait mieux fonctionner lorsque
l'USD/JPY est en régime de volatilité élevée. C'est l'idée retenue du
notebook exploratoire USDJPY-Quant-Trader, pas son modèle prédictif.
Pas de LSTM ni de données d'annonces.

## Avant le résultat

- Témoin : [Tokyo Nikkei v0.1 protégée](../../../mql5/releases/TokyoNikkei-v0.1/README.md).
  Même signal 09:15–09:30 JST, même entrée, stop 20 pips, sortie après
  15 min, pas de TP, risque nominal 0,50 % dans le Testeur sur 10 000 USD.
- Variante : ne conserver un signal que si l'écart-type des **20 derniers
  rendements logarithmiques de clôture D1** USD/JPY est **strictement
  supérieur** à la médiane des **60 valeurs de volatilité précédentes**.
  81 clôtures d'origine sont nécessaires. La clôture D1 du jour n'est
  jamais utilisée ; la plus récente est la veille de cotation clôturée
  sur le serveur OANDA. Pas de report si données manquantes ou incohérentes.
  Aucun réglage de période, percentile, sens, horaire ou stop après coup.
- Deux passes du Testeur MT5 isolé, `InpStop=true`, `InpVolFilter=false`
  puis `true`, ticks réels OANDA et délai simulé 100 ms. Données et dates
  appariées à la passe v0.1 : 24/12/2025–24/12/2026 exclu au paramétrage,
  même fin réellement jouée exigée. Le code distribué v0.1 reste intact.
- Vérifier que le témoin reproduit les ordres et les deals de la v0.1,
  puis que tous les signaux exécutés avec filtre sont un sous-ensemble
  des mêmes dates et sens. Rapprocher les valeurs quotidiennes du filtre
  et les rejets ; afficher net, PF, DD d'équité, nombre de trades et
  stress statique de **+1,7 pip** supplémentaire par trade, à la taille
  effectivement exécutée. Présenter l'effet par semestre et sans le
  trade du 3 août, en diagnostic et non en remplacement du résultat.

Ne poursuivre que si la variante améliore le net **stressé**, reste
positive sous ce stress et conserve PF > 1,30 et DD d'équité < 10 %, avec
au moins 60 trades au total, 25 de chaque côté du 1er juillet et sans
dépendre d'une seule séance pour son gain de base. Les dates ont déjà été
vues : c'est un tri exploratoire, aucun feu vert de déploiement. Aucun
ordre hors Testeur ni changement du démo et de ses **2 % partagés**.
