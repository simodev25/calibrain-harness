# USD/JPY à Tokyo : variante M5 de la branche B

Remplacer exclusivement **H1 par M5** dans le [test B](2026-12-23-usdjpy-tokyo-h1-complement-design.md).
Le sens vient de la dernière clôture M5 par rapport à son EMA 20 et de
la pente des deux dernières EMA M5 clôturées. À 13 h Tokyo, la clôture M5
de référence est celle de 13 h, sans se servir de la bougie qui s'ouvre.

Conserver exactement les dates, le symbole `USDJPY.pro`, le créneau
**13 h–15 h Tokyo**, le délai de 100 ms, le stop de **20 pips**, l'absence
de TP et d'annonce, le risque nominal de **0,50 %** et le dépôt fictif de
10 000 USD. Mêmes ticks et même surcharge de 1,7 pip par trade que pour
les variantes H4/H1 et la confirmation Nikkei A.

Publier M5 seule et sa contribution potentielle les jours sans trade A,
en séparant absence de signal et trous de cotation. Ne lancer A+B que si
M5 seule franchit PF > 1,30, DD d'équité < 10 %, net stressé positif et
si sa contribution aux jours sans signal A est positive sous stress.
Aucun affinement des paramètres sur ces dates déjà vues, pas d'EA
graphique, pas d'ordre hors Testeur ni de modification des **2 % partagés**.
