# Scraper ETH — verdict sur ticks réels

**Question.** Le clone `scraper-eth` (transfert de la géométrie Scraper Gold) est-il
rentable sur des cotations exécutables, et quels réglages le corrigeraient ?

**Méthode.** Rejeu du moteur validé sur des **ticks réels** importés du courtier
(fenêtres de 10 min vérifiées), pas sur la reconstruction M1. 12 jours ouvrés
(26/11 → 11/12/2026), chauffe M1 de 45 jours, paramètres par défaut.

## Résultats

| | |
|---|---:|
| Trades | **75** |
| Net | **−15,38 R** |
| Win | **32 %** |
| IC 95 % du net | **[−24,1 ; −6,8]** |
| IC 95 % du moyen/trade | **[−0,324 ; −0,090]** |

Les deux intervalles sont entièrement sous zéro : le modèle est **significativement perdant**.

La même période paraissait **positive en M1** (+10,87 R, win 82 %) : l'écart vient de la
**reconstruction intrabar**, qui choisit une trajectoire favorable que les ticks démentent
(même entrée, sortie opposée).

## Diagnostic (ce qui ne peut pas être corrigé par un réglage)

1. **85 % des sorties sont des stops** (70/82), tous moteurs (A/B/C/D) et les deux sens perdent.
2. **Élargir les stops n'aide pas** : ×1 → −1170 $, ×1,5 → −1541 $, ×2 → −1539 $, ×3 → −1023 $.
3. **Les entrées n'ont pas d'edge directionnel** : retour signé après entrée **+0,17 %**,
   **IC 95 % [−0,02 % ; +0,38 %] → contient 0**, médiane −0,05 %, 48 % de positifs.
4. **Aucun bracket TP/SL n'est rentable** : TP +0,5 R / SL −1 R → −0,03 R avant coûts ;
   TP +1 R / SL −1 R → −0,20 R ; TP +1,5 R / SL −1 R → −0,21 R.

## Verdict

> Le signal (cassure de pivot calibrée or) **ne prédit pas l'ETH** sur cotations réelles.
> Aucun paramètre (stop, target, trailing, moteur, filtre de spread) ne rend un signal
> sans edge rentable après coûts.

## Conséquence appliquée

`scraper-eth` (comme les autres clones) est **non validé** : le direct le refuse
(`symbol_models.validated`), il reste en **observation**. Seul `scraper-gold` est validé.

## Pour aller plus loin

Il faudrait un **signal propre à l'ETH**, calibré et validé sur ticks avec train/test.
L'historique M1 du courtier ne permet aujourd'hui que ~12 jours ouvrés de ticks
(départ ≥ 26/11 à cause de la chauffe de 45 j) : c'est insuffisant pour calibrer
honnêtement. Élargir la source de ticks est un préalable.
