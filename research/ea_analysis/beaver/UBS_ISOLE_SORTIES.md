# UBS isolé : transfert des règles de sortie

Rejouer hors ligne les **86 exécutions 3/10** d’UBS Scalp C Plus de novembre, sans le micro-ordre d’initialisation et sans toucher au modèle de placement. Sources : [test natif et empreintes](DECOMPOSITION_SCALPERS.md). Les seules données de chaque position fournies au rejeu `follow_310.simulate` sont le magic, la seconde et le prix du fill, le sens et les protections initiales. Critère strict : seconde, prix, motif et modifications de SL. Le journal et les sorties ne servent pas à prédire le résultat, sauf pour les comparaisons de distances explicitement indiquées comme observées.

| Branche, distance de suivi | Sorties exactes | Modifications exactes / produites / natives |
|---|---:|---:|
| 989, recul fixe 0,80 $ | **34/34** | **46/46/46** |
| 987/988, proxy 1 % de l’amplitude bid de la dernière séance cotée | **33/52** | **49/76/78** |
| 987/988, distance du jour lue a posteriori lorsque mesurable (témoin conditionnel) | **52/52** | **78/78/78** |

Le seuil d’activation testé reste **0,80 $**, sans recalibrage. Les **9 positions propres à UBS** (1 × 987, 4 × 988, 4 × 989), absentes du Combo de novembre, donnent **9/9 sorties et 6/6 modifications** avec les règles figées sans distance a posteriori. Parmi ces six modifications, trois se font **au fill** : ce sous-ensemble ne fournit donc pas une mesure nouvelle du recul quotidien de 987/988. Les 77 autres positions ont aussi été observées dans le Combo ; on ne les traite pas comme des cas indépendants.

## Le recul est transférable entre positions déjà observées du même jour

Pour 987/988, les modifications **après le fill** donnent une distance unique par date sur les **10 jours** où elle est mesurable. Pour vérifier qu’il ne s’agit pas d’un ajustement propre à chaque ticket, prendre uniquement la première modification d’**une autre position** déjà imprimée **avant** le fill à prédire. **11 positions sur 4 jours** sont éligibles. Aucun prix de sortie du ticket à prédire n’entre dans le calcul.

| Recul fourni au fill des 11 positions | Sorties exactes | Modifications exactes |
|---|---:|---:|
| Proxy 1 % de l’amplitude bid | 4/11 | 8/19 |
| Distance déduite d’une modification strictement antérieure le même jour | **11/11** | **19/19** |

Exemple : la révision du ticket `#67` à **06:30:20 le 12 novembre** donne **0,85 $**. Pour `#68`, exécuté plus tard à **07:46:40**, ce recul prédit le stop **3 967,25**, là où le proxy de 0,84 $ donne **3 967,24**. Cette prédiction dans l’ordre du temps **dépend encore d’un événement natif antérieur du même jour** : elle ne calcule pas la distance du premier ordre du jour à partir des cotations seules.

## Décision

Conserver 989 comme référence de sortie **à entrée connue**. Pour 987/988, cibler la **source de la distance commune du jour**, pas l’activation ni une formule propre à chaque magic. Sur les 12 dates de novembre et début décembre où le recul est observable dans le Combo, multiplier par 1 % le range ask de la veille en retrouve **4/12** (range bid : **3/12** ; true range bid : **3/12**). Ces substitutions ne résolvent pas le problème. N’introduire une formule qu’après un contrôle qui la distingue d’une autre et un rejeu sans modification native comme entrée. Aucune règle de placement ni de sortie n’a été changée dans le moteur ; aucun nouveau test MT5.
