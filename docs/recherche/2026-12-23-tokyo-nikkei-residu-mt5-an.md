# Tokyo Nikkei : test natif annuel du filtre dollar

**Le filtre améliore le rejeu annuel, sans démontrer sa robustesse.**
Les deux passes sont natives dans le Testeur MT5 avec lots recalculés
sur chaque équité, stop 20 pips, sortie après 15 minutes et risque
nominal demandé de 0,50 %. Le témoin reproduit exactement les ordres
et les deals du test annuel de la v0.1 protégée.

| Testeur MT5, 10 000 USD fictifs | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| V0.1 sans filtre | 129 | +262,65 | 1,34 | 2,08 % | −282,32 |
| **V0.1 avec filtre dollar** | **62** | **+432,93** | **2,38** | **1,30 %** | **+168,12** |

Période demandée du **24/12/2025 au 24/12/2026 exclu**, effectivement jouée
jusqu'au **22/12/2026 à 23:59:58 serveur**. MT5 rapporte 100 % de ticks
réels et 108 215 939 ticks USD/JPY dans chacune des passes. Le périmètre
réutilise des dates examinées et inclut le test précédent sur six mois :
pas de validation indépendante. La surcharge de coût est une hypothèse
appliquée aux volumes exécutés, pas une mesure de coûts chez OANDA.

| Filtre dollar | Trades | Net USD | PF | Stress +1,7 pip/trade |
|---|---:|---:|---:|---:|
| Avant le 1er juillet | 32 | +24,97 | 1,14 | −109,51 |
| Depuis le 1er juillet | 30 | +407,96 | 4,01 | +277,63 |
| Année hors 3 août, diagnostic | 61 | +110,98 | 1,35 | −149,46 |

Le 3 août rapporte **321,95 USD** (74 % du gain filtré). Le résultat
stressé de l'année filtrée est positif, mais ne tient pas sans ce jour
et reste négatif dans le premier bloc. Aucun réglage après lecture.

## Couverture et attribution

Sur les **129 signaux** initiaux identiques : **79 évaluables**, dont
**62 gardés et 17 rejetés** ; **50 non évaluables**, dont 33 sans cotation
valide et 17 désynchronisés. Aux lots et remplissages **du témoin**, les
79 dates comparables rapportent +290,71 USD (−42,67 sous stress) ; garder
les 62 rapporte +430,45 USD (+168,87 sous stress). Les 17 rejets valaient
−139,74 USD (−211,53 sous stress). L'appariement confirme l'effet de la
sélection ; ce n'est pas un autre DD d'équité composé.

Comparaison avec la lecture directe de l'archive : 127 décisions sur 129
concordent. Les 29 et 30 décembre 2025 sont marqués manquants dans le
Testeur avant la disponibilité des séries de ticks de contrôle dans le
journal. En lecture directe, le 29 passe le filtre et le 30 reste
désynchronisé. Aucun trade n'a été ajouté au rapport natif a posteriori.

**Verdict : candidat en observation, pas de remplacement de la v0.1.**
Aucun ordre hors Testeur ni changement du démo, des **2 % partagés** ou
du relevé prospectif programmé.

[Protocole avant résultats](../superpowers/specs/2026-12-23-tokyo-nikkei-residu-mt5-an-design.md).
Preuves locales : `tokyo-nikkei-residu-mt5-an-HGS8Wn1Z/result-zh97i5x3`
(`temoin.htm`, `residu.htm`, journaux, `metrics.json`, décisions, trades,
`archive-comparison.json`, configuration et empreintes des données).
