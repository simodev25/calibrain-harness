# E146 — départager les limites d’âge des ventes C et D

**Question.** Le plafond de 199 H1 pour C vente explique un ordre en trop en juin, mais n'a pas été discriminé en vente. D achat s'arrête à 234 H1 ; ne pas supposer la symétrie de D. Vérifier les deux sur une séance froide déjà étudiée, sans ouvrir SG-V1.

**Contrôle.** Reprendre `june-cold` (E92, 08/06–11/07/2026) sur un symbole neuf avec le flux de chauffe importé et vérifié E106, mêmes 95 entrées, 10 000 USD, 1:100, M15 et OHLC 1 min à 100 ms. Exiger même trace ordonnée, même solde et même nombre de ticks. Au premier tick à 00:05, natif **A achat 4 473,19 ; C achat 4 471,99 ; D achat 4 512,82**, sans vente C/D, Bid/Ask **4 321,32/4 321,34**. Les achats antérieurs à la vente ciblée, la cotation et la marge doivent rester comparables avec les variantes.

**Interventions préenregistrées.** Dans chaque variante, abaisser uniquement le plus bas d'une M1 de chauffe pour former la même ancre brute **4 309,00**. Le modèle local vérifie la visibilité, l'âge coté, l'absence de cassure avant le tick et la faisabilité des offsets. Pour C, déplacer l'ancre de 199 à 200 H1 ou garder la date à 199 et ajouter une H1 plate de chauffe au même temps civil. Pour D, placer l'ancre à 234 puis à 235 H1. Ne pas déduire l'âge du seul `H1: history begins` : contrôler la série M1 persistée et le nombre effectif de H1 de chauffe.

| Bras | C vente à 4 311,50 si maximum 199 | D vente à 4 310,50 si maximum 234 |
|---|---|---|
| Contrôle | Non | Non |
| 199 | Oui | Possible après C ; comparer séparément le budget et le chemin |
| 200 | Non | Oui si aucun nouveau veto |
| 199 + 1 H1, même temps civil | Non | Oui si aucun nouveau veto |
| 234 | Non | Oui |
| 235 | Non | Non |

**Budget et dépendances.** Six passages maximaux sur `MT5-sg`, en série (un testeur), puis vérification et retrait des seuls symboles du labo. Si le contrôle diffère, ne pas lancer les variantes. Si la chauffe plate n'est pas vue par MT5 ou change les achats avant la décision, le contraste de temps civil est non concluant. Budget indicatif : quelques minutes pour contrôle et passage des cinq variantes, vérification indépendante du flux dans chaque bras. Aucun ordre connecté.

## Résultat natif

Le contrôle reproduit **520/520 événements étendus** (dont le `10019`), les champs de placement, les moteurs et le solde **12 220,95 USD** de `june-cold`. Chaque passage utilise **135 436 ticks**, **2 268 barres M15** et les mêmes 95 paramètres. Les achats et la cotation à 00:05 sont identiques. La chauffe compte **8 376 H1**, sauf le contraste à ancre fixe, où MT5 en compte bien **8 377**. Le premier import, incomplet, a été rejeté avant de lancer le testeur ; il n'entre dans aucun résultat.

| Âge de l'ancre brute | C vente à 4 311,50 | D vente à 4 310,50 |
|---|---|---|
| Contrôle | — | — |
| **199** | Pose | Pas de pose (ne tranche pas D : C a consommé le budget) |
| **200** par déplacement de l'ancre | Pas de pose | Pose |
| **200** avec une H1 plate, ancre et temps civil fixes | Pas de pose | Pose |
| **234** | Pas de pose | Pose |
| **235** | Pas de pose | Pas de pose ; trace **520/520** identique au contrôle |

**Conclusion dans les scénarios appariés.** C vente accepte le pivot à **199 H1 cotées** et le rejette à 200, y compris à temps civil constant. D vente accepte à **234** et rejette à 235, à prix, marge et cotation appariés ; une séparation du temps civil propre à D vente reste utile si d'autres cas la contredisent. Ces bornes sont cohérentes avec les contrastes déjà réalisés côté achat, mais ont été testées séparément. Le code autonome de C utilise la borne vérifiée ; aucun moteur A/B/D n'est publié. Les expériences ne valident pas le preset complet.

**Vérifications.** Test Python rouge → vert à la frontière C 199/200 au même instant ; rejeux C inchangés (**146/146 vente, 268/268 achat, 414/414 partagé** ; soldes exacts). Le témoin commun a également retrouvé les **six** séquences de placements de 00:05 en ne lisant que le flux de chaque bras, pas les rapports. Suite Python : **1 175 tests réussis, 2 ignorés**. Les 57 pièces du bundle `sg-e146.X4DkdS/native-evidence` sont scellées et vérifiées. Les six symboles du labo ont été retirés ; le preset dédié est restauré, et les empreintes du terminal principal et de l'historique courtier concordent.
