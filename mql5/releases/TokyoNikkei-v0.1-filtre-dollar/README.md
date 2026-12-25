# Tokyo Nikkei v0.1 + filtre dollar — Testeur MT5 uniquement

**Version de recherche retenue**, en fichiers séparés, sans ZIP. Le
témoin [Tokyo Nikkei v0.1](../TokyoNikkei-v0.1/README.md) reste intact.
Le binaire et les sources sont ceux du test annuel filtré, sans
recompilation ni modification d'une règle.

## Règles et paramètres

| Paramètre | Valeur |
|---|---|
| Instrument tradé | `USDJPY.pro`, Testeur M15 ; aucun ordre sur les instruments de contrôle |
| Confirmation initiale | Entre 9 h 15 et 9 h 30 Tokyo, acheter si USD/JPY et `JP225.pro` montent, vendre si les deux baissent, sinon s'abstenir. Nikkei : 15 bougies M1 clôturées. |
| Filtre dollar | Même sens pour `r_USDJPY + (r_EURUSD + r_GBPUSD)/2`, en rendements logarithmiques de la fenêtre. |
| Qualité des cotations | Pour EUR/USD et GBP/USD, dernier tick strictement avant chacune des bornes, âge ≤ 5 s et écart EUR/GBP ≤ 2 s. Sans cotation admissible, pas de trade. |
| Entrée et fréquence | Premier tick entre 9 h 30 min 01 s et 9 h 30 min 05 s, un ordre maximum par jour bancaire japonais. |
| Sortie | Stop **20 pips**, pas de TP, sortie au premier tick après **15 minutes** depuis l'exécution simulée. |
| Taille | Risque nominal **0,50 %** de l'équité au prix demandé, lots arrondis vers le bas, notionnel ≤10×. |
| Testeur | **10 000 USD** fictifs, ticks réels OANDA (`Model=4`), délai de **100 ms**. Aucune annonce. |

Le [preset](Tester-stop20-filtre-dollar.ini) fixe explicitement
**`InpStop=true` et `InpResidual=true`**. Ne pas utiliser les paramètres
par défaut à la place du preset. Pour reproduire le test, utiliser un
**laboratoire MT5 isolé**, les symboles et l'historique `OANDATMS-MT5`,
avec la convention de Varsovie (UTC+1 hiver, UTC+2 été). Le Testeur doit
trouver le binaire sous `MQL5/Experts/TokyoNikkei-v0.1-filtre-dollar/`
dans ce laboratoire. Jamais sur un graphique : le binaire refuse
l'exécution hors Testeur et en optimisation. L'historique du courtier
n'est pas redistribué. Le calendrier du paquet couvre l'essai livré ;
vérifier les jours bancaires japonais pour tester un autre millésime.

## Résultat de la passe livrée

| Testeur MT5 annuel, 10 000 USD fictifs | Trades | Net | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| V0.1 sans filtre | 129 | +262,65 USD | 1,34 | 2,08 % | −282,32 USD |
| **V0.1 + filtre dollar** | **62** | **+432,93 USD** | **2,38** | **1,30 %** | **+168,12 USD** |

Période demandée du 24/12/2025 au 24/12/2026 exclu ; dernier tick joué
le 22/12/2026 à 23:59:58 serveur. Sur 129 signaux : **62 gardés, 17
rejetés et 50 non évaluables**. Hors 3 août : **+110,98 USD, PF 1,35**,
mais **−149,46 USD** sous la surcharge. Les dates ont déjà été étudiées :
pas de nouvelle validation indépendante ni de validation FTMO.

## Fichiers

- [Binaire `.ex5`](TokyoNikkeiResidualLab.ex5) et
  [source `.mq5`](TokyoNikkeiResidualLab.mq5), avec les trois `.mqh` du
  banc annuel d'origine.
- [Preset protégé et filtré](Tester-stop20-filtre-dollar.ini),
  [rapport MT5](TRYear_zh97i5x3_residu.htm),
  [trades](residu-trades.csv), [décisions](residu-decisions.csv),
  [métriques](metrics.json) et [empreintes](SHA256SUMS).
- [Rapport de recherche annuel](../../../docs/recherche/2026-12-23-tokyo-nikkei-residu-mt5-an.md)
  et [suivi prospectif](../../../docs/recherche/2026-12-23-tokyo-nikkei-observation-residu.md).

**Non déployé.** Ce n'est pas un quatrième robot actif. Les trois
Forward, les **2 % partagés** et le relevé prospectif programmé restent
inchangés.
