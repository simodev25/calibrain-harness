# Tokyo Nikkei : une entrée limite de 30 secondes ne tient pas

**Décision : garder l'entrée au marché comme référence.** La limite au
milieu du spread obtient un meilleur prix sur les opérations qu'elle
remplit, mais manque trop de mouvements rentables. Elle est inférieure
au témoin avant et après la surcharge de coûts.

| Rejeu à taille fixe sur 127 signaux appariés | Exécutions | Net bid/ask | PF | Stress +1,7 pip/exécution |
|---|---:|---:|---:|---:|
| Marché, témoin | 127 | +105,5 pips | 1,35 | −110,4 pips |
| Limite 30 s, sans remplacement | 83 | +17,0 pips | 1,07 | −124,1 pips |

Les **83 fills** simulés (65 %) gagnent **17,8 pips** sur le seul prix
d'entrée, soit **0,21 pip par fill**. Le résultat de ces mêmes dates au
marché est −0,6 pip. Mais les **44 dates sans fill** auraient produit
**+106,1 pips** au marché ; elles valent zéro dans le résultat limite.
Le 3 août est le meilleur jour du modèle limite ; sans lui, **−108,1 pips
et PF 0,56**, en diagnostic. Un signal sur 128 est non évaluable avec les
prix du témoin : aucune cotation n'a été imputée.

Rejeu Python sur les ticks bid/ask OANDA, du 24/12/2025 au 22/12/2026
inclus. Pour accepter un fill, le prix exécutable doit traverser le
niveau d'au moins un tick sur deux cotations distinctes séparées de
100 ms à une seconde, sans retour intermédiaire, pendant les 30 secondes.
Ce n'est **pas** un test de priorité dans la file ou un remplissage natif
certifié. Le DD d'équité n'est pas mesuré ici. Six tests synthétiques
passent ; la comparaison des fills, écarts d'entrée et trades manqués a
été rapprochée. Aucun ordre, aucune annonce et aucun changement de la
v0.1 ou du démo et de ses **2 % partagés**.

[Protocole avant résultats](../superpowers/specs/2026-12-23-tokyo-nikkei-plans-1-2-design.md).
Preuves : `tokyo-nikkei-plans-1-2-wDJuzL3S` dans le dossier temporaire
OpenCode (`limit.py`, `test_limit.py`, `limit-trades.csv`,
`limit-metrics.json`).
