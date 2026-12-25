# Tokyo Nikkei : deuxième ordre sur repli, pas sur le même tick

Expérience ponctuelle **Testeur MT5 uniquement**, compte simulé hedging.
Le [banc à deux ordres immédiats](2026-12-23-tokyo-nikkei-deux-ordres-design.md)
reste le témoin : les deux jambes y engagent chacune 0,25 % nominal au
même signal. Comparer aussi la v0.1 à un seul ordre de 0,50 %. Ne pas
utiliser comme témoin principal le risque total doublé à 1 %.

- Même signal initial, données, dates, filtre dollar, délai simulé 100 ms,
  stop de 20 pips et sortie après 15 minutes depuis le remplissage de
  chaque position. L'ordre 1 entre comme dans le test réparti précédent,
  avec un budget de **0,25 %**. L'ordre 2 dispose au plus des **0,25 %**
  réservés à l'équité avant le premier envoi ; les lots sont arrondis par
  défaut et le plafond de notionnel est réparti entre les deux.
- Après le remplissage complet de l'ordre 1, attendre une cotation
  ultérieure. Pour un achat, déclencher un ordre au marché seulement si
  l'ask est au moins **5 pips sous** le premier prix exécuté ; pour une
  vente, si le bid est au moins **5 pips au-dessus**. L'ordre 1 doit
  toujours être ouvert. Une seule tentative, **strictement avant les
  5 minutes** suivant le premier remplissage ; sinon, aucun ordre 2.
  Il ne s'agit pas d'une limite en attente ; le prix peut évoluer durant
  le délai simulé. Le stop de l'ordre 2 est calculé à 20 pips de son
  prix demandé, sans changer le stop ou la sortie de l'ordre 1.
- Vérifier le nombre de signaux et de premiers ordres, les délais de
  déclenchement du second, les expirations et refus, l'exposition
  simultanée et les sorties. Rapporter net, PF par signal, DD d'équité
  et surcharge hypothétique de +1,7 pip par trade, avec et sans le
  meilleur jour en diagnostic. Mesurer aussi la baisse éventuelle de
  l'exposition moyenne : l'ordre 2 n'est pas garanti.

Aucune recherche de seuil après résultat, aucune nouvelle validation
indépendante sur cette période déjà vue. Aucun EA opérationnel ni
ordre hors Testeur ; la v0.1, le démo, les **2 % partagés** et le relevé
programmé restent inchangés.
