# Tokyo Nikkei : deux ordres sur un même signal dans MT5

**Le découpage en deux change peu le résultat à risque nominal égal.**
Doubler la taille augmente le gain et le drawdown, sans créer de signal
supplémentaire ni de diversification.

| Passe sur le même compte hedging simulé | Signaux | Trades | Net USD | PF par signal | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|---:|
| 1 × 0,50 % | 62 | 62 | +432,93 | 2,38 | 1,30 % | +168,12 |
| **2 × 0,25 %**, total 0,50 % | 62 | 124 | **+437,46** | **2,43** | **1,27 %** | **+176,85** |
| 2 × 0,50 %, total 1,00 % | 62 | 124 | +879,19 | 2,40 | 2,57 % | +342,02 |

- **62 paires remplies sur 62** dans chaque passe à deux ordres, sans
  rejet, avec deux positions ouvertes simultanément. Les trois passes
  conservent les mêmes dates de signal et le même sens. Les 124 trades
  sont deux exécutions par signal, pas 124 occasions indépendantes.
- À risque nominal égal, l'écart de net est **+4,53 USD**. Les lots
  arrondis par ordre et les prix d'exécution ne sont pas strictement
  identiques ; l'écart entre les deux prix d'entrée atteint 0,3 pip.
- À taille doublée, le DD passe de **1,30 % à 2,57 %**. Le risque maximal
  estimé au stop au prix exécuté est **1,054 %**, contre **0,527 %** pour
  le témoin et **0,529 %** pour les ordres répartis. Ce sont des estimations
  au stop, non des garanties de perte maximale.
- Sans le **3 août**, les résultats avec surcharge sont respectivement
  **−149,46**, **−140,85** et **−293,38 USD**. Cette séance est conservée
  dans le résultat officiel.

Période demandée du 24/12/2025 au 24/12/2026 exclu ; dernier tick joué le
22/12/2026 à 23:59:58 serveur. Modèle ticks réels OANDA, 10 000 USD fictifs,
stop 20 pips, pas de TP, sortie après 15 minutes depuis le remplissage et
délai simulé 100 ms. Le témoin reproduit les ordres et les deals M5 de la
v0.1. Les deux ordres sont envoyés successivement par le **même banc** ;
le test ne modélise pas deux EA concurrents sur des graphiques distincts.
Le stress est une surcharge hypothétique, pas une mesure de frais réels.

[Protocole avant résultats](../superpowers/specs/2026-12-23-tokyo-nikkei-deux-ordres-design.md).
Preuves locales : `tokyo-nikkei-dual-order-26nQIwGx/result-qc7qt4ng`
(trois rapports, journaux, `*-day.csv`, `metrics.json`, sources et
empreintes des entrées). Aucun nouveau paquet, ordre hors Testeur ou
changement du démo et des **2 % partagés**.
