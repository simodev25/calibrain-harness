# Tokyo Nikkei v0.1 filtre dollar : un binaire M5/M15

Fusion approuvée : **un seul binaire**, **deux presets**, **un seul flux de
décision par passe**. M5 et M15 ne sont pas deux stratégies à additionner :
les deux tests précédents produisent les mêmes ordres et les mêmes deals.

- Nouvelle livraison séparée `mql5/releases/TokyoNikkei-v0.1-filtre-dollar-M5-M15/`,
  en fichiers indépendants, sans ZIP. Conserver les dossiers antérieurs.
- Seule modification MQL5 : accepter `_Period` égal à **M5 ou M15**, et
  refuser les autres unités, le mode graphique et l'optimisation.
  Préserver la fenêtre **09:15–09:30 JST**, le Nikkei M1, le résidu dollar,
  l'entrée sur ticks, le stop 20 pips, les 15 minutes depuis le fill, le
  risque nominal 0,50 % dans le Testeur et la limite d'un ordre par jour.
- Les deux presets du Testeur pointent sur le même `.ex5`, fixent
  `InpStop=true` et `InpResidual=true` et diffèrent uniquement par
  `Period` et le nom du rapport. Même historique OANDA, mêmes dates et
  ticks réels que les deux tests existants. Vérifier la parité des
  décisions, ordres, deals et DD d'équité entre M5, M15 et les références.
- Ne pas promettre un gain doublé ou un nouveau test hors échantillon.
  Aucun ordre hors Testeur, aucun changement des trois Forward, du démo,
  de ses **2 % partagés** ou du relevé prospectif programmé.
