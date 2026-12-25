# Tokyo Nikkei : test de deux ordres sur un signal

Expérience ponctuelle demandée, limitée au **Testeur MT5**. Les deux
presets M5 et M15 de la v0.1 filtrée produisent le même signal. Le
Testeur utilisera un seul banc M5 qui évalue ce signal une fois et envoie
un ou deux ordres consécutifs sur **le même compte simulé hedging**. Il
ne s'agit pas de faire courir deux instances sur le terminal démo ou de
tester leur concurrence.

Comparer, avant résultat :

| Passe | Ordres au même signal | Risque nominal demandé |
|---|---:|---:|
| Témoin | 1 | 0,50 % |
| Deux ordres à risque constant | 2 | 0,25 % par ordre, 0,50 % total |
| Deux ordres à taille d'origine | 2 | 0,50 % par ordre, 1,00 % total |

Même période, données OANDA, signal et filtres de la
[v0.1 M5/M15](../../../mql5/releases/TokyoNikkei-v0.1-filtre-dollar-M5-M15/README.md).
Le montant nominal des deux ordres est calculé sur l'équité avant le
premier et arrondi séparément vers le bas. Le plafond de notionnel de
10× est réparti entre les ordres. Les deux ordres ont le même sens, le
même prix demandé et le même stop de 20 pips depuis ce prix. Chaque
position est suivie par ticket et sort au stop ou au moins 15 minutes
après son propre remplissage ; délai simulé 100 ms. Les refus, écarts de
prix et éventuels remplissages incomplets doivent être visibles.

Vérifier la parité du témoin avec le rapport M5 déjà livré, la même liste
de signaux, les nombres d'ordres et de remplissages et le maximum de
positions ouvertes ensemble. Comparer net, PF, DD d'équité et stress
de +1,7 pip par trade exécuté. Si la taille d'origine est doublée, un
gain plus grand ne constitue pas un gain de signal ; même marché, même
sens et même fenêtre. Les dates ont déjà été étudiées. Aucun nouveau
paquet opérationnel, changement du démo ou des **2 % partagés**.
