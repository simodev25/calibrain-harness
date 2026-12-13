# X21 — quelle information les encours de cinq ETF ajoutent-ils au momentum ?

[Protocole gelé](PROTOCOL.md) · [Résultat et décision](RESULTS.md). Répertoire d'analyse indépendant du moteur MT5. La bibliothèque standard et NumPy suffisent au score ; la capture des données est une étape distincte.

## L'expérience en une équation

Si le fonds possède `A` de valeur nette avant le mouvement, cible un levier quotidien `L` et que l'indice gagne `r`, son exposition initiale, valorisée après le mouvement, est `L A (1+r)`. Son exposition désirée, sans création ni rachat, devient `L A (1+L r)`. La différence est `A L(L−1) r`. Ainsi UPRO (+3) et SH (−1) peuvent **tous deux devoir acheter** après une hausse. Les cinq coefficients `L(L−1)` sont positifs : **le signal ETF ne change jamais le sens du momentum ; seule la sélection des jours peut apporter de la valeur.** D'où trois contrôles : cash, amplitude seule et amplitude/volume sans encours ; un appariement a posteriori contrôle également la fréquence et le sens sur les jours comparables.

La valeur nette SEC utilisée pour représenter `A` est retardée. Une estimation obtenue par formule ne mesure pas un flux effectivement traité au comptant ; les encours des cinq fonds ne représentent pas tout le marché. Les rendements prix de SPY et l'activité normale des quinze dernières minutes sur SPY sont des proxys du sous-jacent et de la liquidité. Seul le CFD `US500.pro` fournit les prix d'exécution simulés. Aucun prix de fin de journée du CFD n'intervient dans la sélection.

**Pourquoi distinguer le spread et le glissement ?** Le journal du projet ne contient que trois trades `US500.pro` clôturés avant le 6 décembre 2026 avec glissement d'entrée mesuré, et une seule sortie avec référence de glissement (`data/ctb.db`, table `trades`). Ils ne permettent pas d'estimer le coût des deux jambes à ces heures sur six années. Les scénarios de 0,5 et 1 pb par exécution sont donc des hypothèses fixées avant le test ; la colonne bid/ask seul indique le résultat si le prix coté était entièrement obtenu.

## Reproduire depuis la racine

```sh
python3 -B research/etf_close_pressure/test_design.py
python3 -B research/etf_close_pressure/quotes/verify.py
python3 -B research/etf_close_pressure/study.py
python3 -B research/etf_close_pressure/verify_ledger.py
```

`study.py` relit les CSV archivés, recalcule les seuils sur 2020–22, utilise le même bootstrap de semaines pour toutes les politiques et **compare les fichiers existants sans les réécrire**. `--create` sert uniquement à écrire les sorties manquantes dans une copie neuve ; ne remplace pas un résultat existant différent. `scores.json` contient les SHA-256 des entrées et du code de scoring. `daily.csv` conserve y compris les séances où une valeur manque ; `matched.csv` est le diagnostic apparié, pas une politique causale. Les sommes de pb équivalent aux P&L en USD pour un nominal fixe de 10 000 USD par position entière, sans levier ni réinvestissement. Un `bp_day` divise la somme nette par les séances du panel commun, pas par les seuls trades.

**Calendrier.** `xnys.csv` couvre aussi la chauffe avant 2020. Génération : `uv run --no-project --isolated --python 3.12 --with exchange-calendars==4.11.2 python -B research/etf_close_pressure/calendar_source.py`. Les dates pleines 2020–25 concordent avec la capture indépendante XNYS 4.13.4 dans `quotes/`. Demi-séances et date exceptionnelle du [9 janvier 2025](https://ir.theice.com/press/news-details/2024/The-New-York-Stock-Exchange-Will-Close-Markets-on-January-9-to-Honor-the-Passing-of-Former-President-Jimmy-Carter-on-National-Day-of-Mourning/default.aspx) exclues. Leurs rendements ne sont pas inventés pour remplir un trou.

**Concentration des pertes (contrôle descriptif après score).** En test, 22 mois sur 36 ont au moins un trade ETF coté. Avril 2025 est le pire mois (8 trades, −254,26 USD pour 10 000 USD de nominal constant), mais les autres mois réunis perdent encore 478,57 USD. Identifier ce mois après coup ne fournit pas un filtre qui aurait su l'éviter.
