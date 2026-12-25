# USD/JPY à Tokyo : vente après le fixing écartée

**Décision : ne pas ajouter de robot.** La vente de 10 h à midi perd sur
les deux blocs et fait moins bien que la vente témoin de midi à 14 h sur
les mêmes **932 jours**. Le témoin ne franchit pas non plus les seuils.

| Passe individuelle | Net USD | PF | DD d'équité | Net stressé USD |
|---|---:|---:|---:|---:|
| Après-fixing, 10 h–12 h | −1 394,17 | 0,91 | 17,87 % | −4 826,09 |
| Témoin, 12 h–14 h | −60,88 | 1,00 (0,9958) | 13,97 % | −3 911,85 |

| Bloc | Jours appariés | Après-fixing, net USD | Témoin, net USD | Écart après-fixing − témoin, pip/trade |
|---|---:|---:|---:|---:|
| 2023–2024 | 489 | −1 138,71 | −216,44 | −0,81 |
| 2025–octobre 2026 | 443 | −255,46 | +155,56 | −0,42 |
| Ensemble | 932 | −1 394,17 | −60,88 | −0,62 |

Le stop de 20 pips est déclenché 289 fois après le fixing, contre 186
sur le témoin. Le stress débite 1,7 pip aux volumes effectivement exécutés
sans redimensionnement de la courbe. On ne conclut pas à l'absence de tout
effet de fixing : seule cette règle, cette durée et cette exécution sont
testées. Pas de balayage des heures ou des stops après coup.

## Données et rapprochements

- Deux passes du Testeur MT5 isolé, `USDJPY.pro`, du 01/01/2023 au
  01/11/2026 exclu, même historique initial apparié, 267 573 628 ticks par
  passe et **99 % de ticks réels** affichés. Capital fictif 10 000 USD,
  risque nominal 0,50 % au stop à l'envoi. Le 25 décembre est sans entrée
  dans chaque passe pour 2023, 2024 et 2025 ; aucune date de trade n'est
  exclusive à une passe.
- Deux refus de fermeture horaire du témoin (`10036`) sont rapprochés avec
  des stops natifs qui ont déjà fermé les mêmes positions au même instant.
  L'un s'exécute à 15:07:31 Tokyo en juillet 2024, au-delà de l'heure cible
  et au-delà du prix stop. Aucune clôture n'est retranchée du résultat. En
  retirant ces deux jours des deux passes pour un contrôle de sensibilité,
  l'écart défavorable est de −0,72 pip par trade au lieu de −0,62.
- Le [protocole](../superpowers/specs/2026-12-23-usdjpy-tokyo-post-fixing-design.md)
  copié avant le test est inchangé. Fenêtres déjà vues dans d'autres
  travaux, pas de test indépendant. Aucun ordre hors Testeur, aucun
  changement du démo et pas de rejeu portefeuille à quatre.

Preuves : dossier temporaire OpenCode
`usdjpy-tokyo-fixing-tLIWYBx1/result-pu0lg8xw` (`metrics.json`, deux rapports
et journaux natifs, trades CSV, `temoin-close-races.log`, calendrier,
protocole et empreintes des données initiales).
