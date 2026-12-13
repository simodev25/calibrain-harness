# Combo approximatif Gold Beaver — spécification

**Date :** 2026-12-08
**Statut :** à construire. **Ce n'est pas un clone fidèle** : c'est un robot qui
trade les 15 magics avec les règles **confirmées**, dont les écarts sont
**mesurés** et **documentés**. Chaque écart est étiqueté ; aucune exception codée
en dur pour coller aux journaux.

## Pourquoi approximatif

Trois règles de **sélection** restent non observables (UBS : quel extrême est
suivi ; Hoggy : quel pivot ; marge : ordre d'admission). Elles bloquent un clone
exact. On livre à la place un robot utilisable, honnête sur ses limites.

## Périmètre

Mode 38, `GOLD.pro` M15, hedging, démo, testeur. Magics : `909`, `945–953`, `959`,
`962`, `963`, `987`, `988`, `989`. Lot natif = `solde réalisé × 0,0000116`,
arrondi au centième. Marge partagée.

## Règles par branche

### 962 (confirmé, déjà porté)
Approche du haut/bas **bid** de la veille ; ask achat / bid vente ; une tentative
par sens et par jour. `SL = opposé ∓ 400`, `TP = opposé ± 5100`. Sortie :
`gain ≥ 1 $ → stop = sommet − 80` ; sinon bracket serveur.

### 963 (confirmé, déjà porté)
Pivot **H4** projeté (475 ppm achat / 610 ppm vente), confirmation 8+6, franchissement
à T−20, demande à l'ouverture M1 suivante. SL initial `niveau − s·1500`, **aucun
TP**. Cycle `next_open` + verrou `cash_530`.

### 987 / 988 / 989 (UBS — approximatif)
- **Niveau (±82 %)** : extrême **opposé** des 96 M15 terminées (haut pour un achat,
  bas pour une vente), décalé **vers l'intérieur** de **200 c (987)** / **100 c
  (988, 989)**. Écart connu : la **sélection** de l'extrême (18 % des cas).
- **Cadence** : revue M5 ; départ `01:02` et reprise de 16 h : **approximés** (le
  déclencheur exact des 987/988 n'est pas identifié).
- **Sorties** : 989 → 300 c au fill puis 0,80 $ depuis l'extrême favorable,
  clôture marché si le stop candidat est dépassé (37/37 connus). 987/988 →
  distance de suivi **variable** : approximation 1 % du range de la dernière
  séance, seuil d'activation 0,80 $ (**approximation assumée**).
- **Bracket** : `SL 300 / TP 1000` (3 $/10 $).

### 945–953, 959 (Hoggy — approximatif)
- **Bracket par signature** : `1,80/16 · 1,90/15 · 2,00/14 · 2,00/15 · 2,10/13 ·
  2,20/14 · 2,20/21 · 2,30/14` (9 signatures ; `950` et `953` partagent `1,80/16`).
- **Niveau** : pivot **H1/H4 confirmé non cassé**, à ≈ **2–2,8 $** près. La
  **sélection** est le point faible : on choisit le pivot confirmé le plus proche
  du côté exécutable — **approximation assumée** (l'original ne le fait pas ainsi).
- **Cadence** : réaction au tick. **959** : traité comme le reste de la famille.

### 909 (init)
Micro-lot au démarrage. Reproduit tel quel.

## Marge (confirmé)

- **Budget d'admission** : admettre une requête si
  `max(résa achat, résa vente + besoin) ≤ marge libre`.
- **Retrait** : toutes les 15 s, si la réservation d'un côté dépasse **95 %** de
  la marge libre, retirer le ticket au **prix d'entrée demandé le plus haut**
  (égalité : plus grand ticket), répéter.
- **Priorité d'admission** (entre requêtes simultanées) : **non identifiée** —
  approximation : admettre dans l'ordre des magics croissants.

## Ce qui est étiqueté comme écart

| Branche | Écart documenté |
|---|---|
| 987/988/989 | sélection de l'extrême (18 %) ; cadence `01:02`/16 h ; distance 987/988 |
| 945–953/959 | sélection du pivot et première pose |
| marge | priorité d'admission |
| 962 | l'achat du 26 octobre (extra connu) |

## Critère de livraison (pas d'acceptation exacte)

- Le robot tourne dans le testeur, trade les 15 magics.
- Un **rapport d'écarts chiffré** : sur la fenêtre d'essai, taux de décisions
  reproduites par branche (entrées, sorties) et volume d'écarts, en regard du
  natif. On ne masque aucun extra, on n'en corrige aucun par exception.

## Portage

MQL5, en étendant `MQL5/Experts/OpenCode/Beaver962963/Beaver962963.mq5` : ajouter
la marge (budget + retrait), le lot natif, la branche UBS, la famille Hoggy, puis
909. Réutiliser `Journal.mqh`.

## Laissé au constructeur

Découpage, nommage, mode de persistance des ancres/pivots, granularité des runs
d'essai, format exact du rapport d'écarts.
