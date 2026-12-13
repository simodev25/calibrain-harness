# Une condition d’armement plausible, trop de faux signaux

Le seuil choisi par F1 sur 2018–21 est **20 dollars de prix par once** entre le côté exécutable et l’extrême des 96 M15 closes. Il s’applique uniquement à la branche `SL=3 / TP=10` de **Combo Scalper**. Toutes les propositions sont engendrées à partir des prix, dans les deux directions ; le journal des placements acceptés ne sert qu’à la calibration du seuil et au score. Le test ne porte ni sur le profil `GOLD ALL`, ni sur toutes les branches du combo.

| Période | Fenêtres M5 | Placements MT5 de la branche | Propositions Python | Correspondances exactes¹ | Rappel | Précision |
|---|---:|---:|---:|---:|---:|---:|
| 2018–21 (ajustement) | 278 362 | 1 680 | 11 812 | 720 | 42,9 % | 6,1 % |
| **2022–25** | **279 718** | **2 227** | **23 038** | **1 157** | **52,0 %** | **5,0 %** |
| 2026 au 4 décembre | 65 284 | 3 036 | 10 242 | 456 | 15,0 % | 4,5 % |

¹ Même minute courtier, sens et niveau **au centime**, avec appariement un pour un. Ce sont des *placements acceptés*, pas des trades. Une seule décision peut produire deux ordres. Un faux signal est une proposition du modèle sans placement accepté correspondant ; le journal ne révèle pas toutes les intentions ou tous les veto internes.

En 2022–25, avec le même nombre de propositions décalées de cinq minutes, le témoin tombe à **35** correspondances, contre **1 157**. Le modèle repère donc un événement de prix qui se produit souvent à la bonne minute, mais génère **21 881** propositions sans correspondance. En 2026 le témoin décalé en retrouve 49, contre 456. **La précision de 50 % définie dans le protocole n’est pas atteinte.** Les années étaient déjà connues d’autres diagnostics ; ne pas assimiler ces fréquences à une confirmation prospective. La qualification échoue même sous cet angle rétrospectif.

La logique testée n’a pas de carnet des ordres en attente : elle peut reproposer des niveaux alors que MT5 les a déjà en portefeuille d’ordres. L’expiration suivie d’un réarmement au même prix est attestée, notamment sur le ticket illustré de GOLD ALL. Tester une machine d’état *propre au modèle* (déjà placé, exécuté, annulé, expiré, marge disponible) est donc plus informatif que d’ajuster le TP. Cette piste n’établit pas que l’absence d’état explique à elle seule les faux signaux. Aucun PF n’a été calculé pour transformer artificiellement un échec de fidélité en résultat de trading.

Reproduction depuis `calibrain-harness` : `python3 -B -m research.ea_analysis.beaver.timing --verify`. [Protocole](ARMEMENT.md) · [code](timing.py) · [scores complets et seuils essayés](results_timing.json).
