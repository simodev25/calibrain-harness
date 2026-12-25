# USD/JPY à Tokyo : variante H1 de la branche B

Remplacer exclusivement **H4 par H1** dans le [test B](2026-12-23-usdjpy-tokyo-h4-complement-design.md).
Le sens vient de la dernière clôture H1 par rapport à son EMA 20 et de
la pente des deux dernières EMA H1 clôturées. À 13 h Tokyo, la clôture H1
de référence est celle de 13 h, pas la bougie qui vient de s'ouvrir.

Conserver exactement les dates, le symbole, l'horloge de Tokyo, le
créneau **13 h–15 h**, le délai de 100 ms, le stop **20 pips**, l'absence
de TP et d'annonce, le risque nominal de **0,50 %** et le dépôt fictif
de 10 000 USD. Même cache USD/JPY, mêmes frais natifs et même surcharge
hypothétique de 1,7 pip par trade que pour A et B-H4.

Publier B-H1 seule et son sous-ensemble des séances sans trade A (puis
sans signal A en écartant les trous de données). Ne lancer A+B que si H1
franchit les critères initiaux : PF > 1,30, DD d'équité < 10 %, résultat
stressé positif seule et sur les jours sans signal A. Aucun autre
paramètre ajusté, même période déjà examinée, pas d'EA sur graphique ni
d'ordre hors Testeur. Les trois Forward et les **2 % partagés** restent
inchangés.
