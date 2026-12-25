# Tokyo Nikkei : le filtre de volatilité améliore le rejeu, pas la validation

**Décision : garder la v0.1 inchangée.** Le filtre de volatilité passe en
positif sous le stress de coûts sur la fenêtre déjà vue, mais le gain
dépend toujours du 3 août 2026 et l'effectif est inférieur au minimum
fixé avant le test.

| Testeur MT5, mêmes dates et même risque | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| v0.1 protégée, témoin | 129 | +262,65 | 1,34 | 2,08 % | −282,32 |
| **Volatilité haute** | **59** | **+272,27** | **1,69** | **1,59 %** | **+22,77** |

Le filtre ne change que l'admission : écart-type des 20 derniers
rendements logarithmiques de clôture D1, comparé à la médiane des 60
valeurs antérieures. La clôture D1 courante est exclue. Les 129 décisions
donnent **59 acceptations, 70 refus**, zéro mesure manquante. Les ordres et
deals du témoin reproduisent exactement ceux de la v0.1 protégée.

- **Avant juillet :** 28 trades, −60,15 USD, PF 0,74 et −177,76 USD sous
  stress. **À partir de juillet :** 31 trades, +332,42 USD, PF 3,05 et
  +200,52 USD sous stress. Le net stressé s'améliore par rapport au témoin
  dans les deux blocs, mais reste négatif dans le premier.
- Le trade du **3 août** rapporte **321,95 USD**. Sans lui, la passe filtrée
  donne **−49,68 USD, PF 0,87** et **−294,81 USD sous stress**. Ce diagnostic
  n'enlève pas le trade du résultat officiel.
- Les **59 trades** sont sous le minimum de 60 du protocole. Aucun autre
  seuil ni aucune autre fenêtre n'a été testé après ces résultats.

Testeur isolé, `USDJPY.pro`, 10 000 USD fictifs, modèle ticks réels OANDA
(qualité rapportée **100 %**, 108 215 939 ticks par passe), délai 100 ms,
stop 20 pips et 0,50 % nominal par entrée. Période effective du
24 décembre 2025 au 22 décembre 2026 inclus, déjà utilisée pour la v0.1.
Le stress est une surcharge appliquée aux lots constatés, pas une mesure
de coûts chez OANDA. Calcul du filtre contrôlé sur des séries
synthétiques et décisions rapprochées avec le journal natif. Aucun LSTM,
annonce, ordre hors Testeur, ni modification du démo ou des 2 % partagés.

[Protocole avant résultats](../superpowers/specs/2026-12-23-tokyo-nikkei-regime-volatilite-design.md).
Preuves locales : `usdjpy-nikkei-vol-Dp8fC5cd/result-9wzzx_qe`
(`temoin.htm`, `vol-haute.htm`, `vol-haute-regime.csv`, journaux,
`metrics.json`, empreintes des données et sources du banc).
