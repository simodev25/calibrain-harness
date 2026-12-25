# Tokyo Nikkei v0.1 + filtre dollar — Testeur MT5 M5/M15

**Un seul binaire et deux presets séparés, sans ZIP.** Cette fusion ajoute
la compatibilité graphique M5/M15 au banc de recherche. Elle n'ajoute pas
une deuxième stratégie ni un deuxième trade. Les versions antérieures
restent disponibles et inchangées.

## Choisir une unité dans le Testeur

- [Preset M5](Tester-stop20-filtre-dollar-M5.ini)
- [Preset M15](Tester-stop20-filtre-dollar-M15.ini)

Les deux presets pointent sur `TokyoNikkeiResidualLab.ex5` dans
`MQL5/Experts/TokyoNikkei-v0.1-filtre-dollar-M5-M15/` **du laboratoire
MT5 isolé**, pas du terminal d'exécution. Ils fixent `InpStop=true` et
`InpResidual=true`. N'utiliser qu'un preset par passe. L'EA refuse les
autres unités, le mode graphique et l'optimisation.

Reproduire avec les symboles et l'historique **`OANDATMS-MT5`** : la
conversion de l'heure du Japon suppose l'heure serveur de Varsovie,
UTC+1 en hiver et UTC+2 en été. Les cotations du courtier ne sont pas
redistribuées. Vérifier le calendrier bancaire pour un autre millésime.

## Règles inchangées

- `USDJPY.pro` tradé ; le Nikkei `JP225.pro` confirme la direction via
  15 bougies **M1 clôturées** de **9 h 15 à 9 h 30 Tokyo**. Le graphique
  du Testeur ne change ni cette fenêtre ni l'unité de ces bougies.
- Le filtre garde le sens initial si le résidu logarithmique
  `r_USDJPY + (r_EURUSD + r_GBPUSD)/2` a le même signe. Cotations de
  contrôle strictement antérieures aux bornes, âgées d'au plus 5 s,
  avec un écart EUR/GBP d'au plus 2 s. Pas d'annonce ni d'ordre sur les
  symboles de contrôle.
- Entrée au premier tick entre 09:30:01 et 09:30:05 JST, un ordre maximum
  par jour bancaire japonais. Stop **20 pips**, pas de TP, sortie au
  premier tick au moins **15 min après l'exécution simulée de l'entrée**
  si la position est encore ouverte.
- Risque nominal **0,50 %** dans le Testeur, lots arrondis vers le bas,
  notionnel ≤10× l'équité. 10 000 USD fictifs, ticks réels OANDA et délai
  simulé de 100 ms.

## Contrôle de parité

Les deux passes natives, sur la période du 24/12/2025 au 22/12/2026
effectivement jouée, donnent chacune **62 trades, +432,93 USD, PF 2,38,
DD d'équité 1,30 %**. Les ordres et deals sont identiques. Les résultats
ne se cumulent pas et ne constituent pas une validation indépendante.

- [Binaire commun](TokyoNikkeiResidualLab.ex5) et
  [source](TokyoNikkeiResidualLab.mq5).
- Rapports [M5](TRBoth_sd95nlor_M5.htm) et [M15](TRBoth_sd95nlor_M15.htm),
  [métriques](metrics.json) et [empreintes](SHA256SUMS).
- [Rapport de fusion](../../../docs/recherche/2026-12-23-tokyo-nikkei-m5-m15.md),
  incluant la comparaison avec les références et le stress.

**Non déployé.** Les trois Forward, le démo, les **2 % partagés** et le
relevé prospectif programmé restent inchangés.
