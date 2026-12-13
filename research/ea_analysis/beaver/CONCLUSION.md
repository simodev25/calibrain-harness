# Pourquoi Gold Beaver y arrive et nous non

> **Mise à jour :** cette synthèse est historique. L'[audit court par ticket](AUDIT_COURT.md) montre que le calendrier **et** les sorties restent imparfaits ; un PF proche ne valide pas le trailing. Il explique séparément le volume, la marge et la première touche des ordres acceptés sur novembre–début décembre.

Synthèse de l'enquête, **Combo Scalper (Mode 38)**, branche stop `3,00 / 10,00`, `GOLD.pro M15`, run achevé PF 1,78. Tout est hors ligne, reproductible, sans accès compte. Ce document ne prétend pas avoir le code de l'EA : il dit où se trouve l'écart et pourquoi.

## La réponse courte

**Ce n'est pas la sortie. C'est la sélection des entrées.**

Test décisif ([exits_pnl.py](exits_pnl.py)) : on **donne** au modèle les entrées natives (temps, sens, prix, SL/TP réels) et on ne fait varier **que** la règle de sortie.

| Branche 3/10, 2022–25 | Entrées | PF natif | PF simulé |
|---|---|---:|---:|
| Trailing constant **0,80 $** ([V6](SORTIE_STRUCTURE.md)) | natives | 1,818 | **1,817** |
| Trailing supposé 2,10 (ancien témoin) | natives | 1,818 | 1,709 |

Avec les **bonnes entrées**, même un trailing simple **reproduit le PF natif**. Avec **nos** entrées, le clone tombe à **PF 0,58** ([README](README.md)). La sortie n'est donc pas le verrou : **le choix des entrées l'est**.

## Pourquoi Gold Beaver y arrive

1. **Il ne trade pas « au hasard », il garde peu d'ordres et longtemps.** Sur 2018–21, il ne pose qu'**1,6 placement/jour** (0,8 minute de placement/jour), avec des ordres en attente qui vivent en médiane **~37 h** ([CARNET.md](CARNET.md)). La rareté est une décision.
2. **Ses niveaux sont des pivots presque déterministes.** Deux runs indépendants (2018–25 et 1995–2026) placent le **même** ordre (minute, sens, prix) dans **3 411 / 3 492** cas. Et les niveaux se lisent dans le prix : **60 %** exacts sur 2022–25 ([NIVEAUX.md](NIVEAUX.md)).
3. **Sa sortie est générique mais appliquée à de bonnes entrées.** Un stop suiveur à distance constante (≈ 0,80 $) sous l'extrême M1, qui ne fait que se resserrer, transforme une entrée ~neutre en PF ≈ 1,8. Ce n'est pas un signal magique : c'est de la **gestion du risque** appliquée à une sélection d'entrée qui a un léger avantage.
4. **C'est un portefeuille.** Mode 38 = **une** des 18 sous-stratégies ; GOLD ALL en combine plusieurs ([INTERFACES.md](INTERFACES.md)).

## Pourquoi nous n'y arrivons pas

1. **On entre au mauvais moment.** Conditionné à la minute native, notre niveau est exact à 60 %. Mais **en autonomie**, notre modèle propose **23 038** ordres là où le natif en accepte **2 227** (2022–25) — soit **~7× trop** — et son rappel plafonne à ~50 % ([ARMEMENT_RESULTATS.md](ARMEMENT_RESULTATS.md)). Le recouvrement final des entrées du clone est de **3,4 %**.
2. **Le déclencheur d'entrée n'est pas ce qu'on croyait.** Nouveau test ([entry_trigger.py](entry_trigger.py)) : placer quand l'extrême des 96 M15 vient de changer n'explique rien — enrichissement **×0,70** (les placements natifs sont même *moins* fréquents à ces moments). Ce qui décide de la cadence reste **non identifié**.
3. **Il garde un seul lot d'ordres par sens à la fois** ([CALENDRIER.md](CALENDRIER.md)). Le prendre en compte fait passer notre **précision de 5 % à 52 %** (2022–25) — un vrai mécanisme retrouvé — mais le rappel retombe à 23 % : la façon dont le sens se **libère** (balayage `InpStaleSweep`) reste à craquer.
3. **On ignore la couche d'acceptation.** L'EA refuse des ordres pour **marge** et **volume** (`Skip ORDER_TYPE_... not enough free margin`, `[Volume limit reached]`) ; c'est ce qui explique une partie des écarts entre les deux runs (205 divergences sur 496).
4. **On ne réplique qu'une branche sur dix-huit.**

## La conclusion, en une phrase

Gold Beaver gagne par sa **sélection d'entrée** (des pivots posés rarement, avec une gestion de marge) et un **stop suiveur discipliné** qui rentabilise cette sélection ; notre clone perd parce qu'il **entre trop souvent et au mauvais moment** — pas parce que sa sortie serait fausse.

**Le prochain verrou est la dérive d'ancre qui déclenche le recalage** : à partir de quelle distance l'ancre doit-elle bouger pour que le robot **annule** (`InpStaleSweep`) et repose ? On sait déjà que ~80 % des re-poses atterrissent pile sur l'ancre courante et que le balayage hebdomadaire (vendredi 14:40, lundi 01:02) en explique une partie ([SWEEP.md](SWEEP.md)). Tant que ce seuil n'est pas fixé, aucune réplique du P&L n'est possible, même avec la bonne sortie.

## Reproductible

```sh
python3 -B -m research.ea_analysis.beaver.exits_pnl --verify        # PF : sortie générique
python3 -B -m research.ea_analysis.beaver.entry_trigger --verify    # cadence d'entrée
python3 -B -m research.ea_analysis.beaver.exits_structure --verify  # forme du trailing
```

Artefacts : [results_exits_pnl.json](results_exits_pnl.json) · [results_entry_trigger.json](results_entry_trigger.json) · [results_exits_structure.json](results_exits_structure.json). Les PF ne portent que sur la branche 3/10 à 0,01 lot ; ce ne sont pas des P&L capitalisés.
