# Ce que l'interface du robot révèle (preuves hors .ex5)

Artefacts fournis par l'utilisateur, **sans toucher au binaire**. On distingue ce qui est *déclaré par l'interface* de ce qui est *prouvé par le journal*.

## 1. Le journal nomme le mode et la plage de magics

Extrait du journal du testeur (`20261206.log`, source `Gold Beaver`), réémis à chaque démarrage :

```
[Mode] using input Mode: 38 (Combo Scalper)
[OnInit] Magic range: base=909, this chart uses 909..989.
[Protection] Smooth
[Margin] one 0.01 lot GOLD.pro needs 216.01 USD margin (account leverage 1:100, free margin 10000.00)
[MCPanel_Show] simulating with days=14
```

- **Mode 38 = Combo Scalper** : c'est écrit noir sur blanc par le robot. Le run analysé (PF 1,78, 2018–25) est donc bien **Combo Scalper**, pas GOLD ALL. Toutes les statistiques déjà calculées (niveaux, armement, carnet) portent sur cette seule sous-stratégie.
- **Plage de magics 909..989 = 81 valeurs.** Le robot réserve donc jusqu'à 81 « emplacements » internes, un par sous-stratégie/branche, à partir du magic de base `InpBaseMagic=909`.
- **`[Protection] Smooth`** confirme le réglage vu en capture.

## 2. Le fichier preset : seulement 23 entrées

`MQL5/Profiles/Tester/Gold Beaver.set` (sauvegardé automatiquement 2026.12.06 23:11) et l'identité `Downloads/Gold Beaver.set`. Quasiment toute la logique est **compilée en dur** ; seuls ces réglages sont exposés :

| Groupe | Entrée | Valeur du run analysé |
|---|---|---|
| Stratégie | `Mode` | **38** (0..38) |
| | `InpBaseMagic` | 909 |
| | `InpSyncOnAttach` | true |
| | `InpStaleSweep` | **true** |
| Lot & risque | `InpUseFixedLot` | false |
| | `InpFixedLot` | 0.01 |
| | `Inp_Lot_Percent` | 11.6 |
| | `InpMaxAtPrice` | **0** (0..10) |
| | `InpMaxSpreadPoints` | 300 |
| Prop firm | `InpPropDailyLoss/MaxLoss/MaxDD/MaxDDBal` | 0.0 |
| | `InpPropCloseAll` / `InpPropFTMO` / `InpPropRandom` | true / false / false |
| Protection | `InpSmoothing` | **6** (énuméré) |
| UI | `InpShowPanel` / `InpChartTheme` / `InpShowLogs` | true / 1 / false |
| Autre | `InpBeOnTick` | **true** |
| | `InpSimSelfCheck` / `InpSimCheckDays` | false / 30 |

Les mêmes entrées reviennent **identiques** pour GOLD.pro, SILVER.pro, BTCUSD, EURUSD, H1 et 2012–2015 : `Mode=38`, `InpSmoothing=6`, `InpStaleSweep=true`. Autrement dit, le choix du symbole/timeframe n'est pas dans le `.set` courant — il est fixé au lancement du test.

Deux noms comptent directement pour nos mesures :
- **`InpStaleSweep`** (« balayage des ordres périmés ») : mécanisme explicite de retrait d'ordres en attente, cohérent avec les **1 675 annulations « sans motif journalisé »** du registre (`native_book.json`).
- **`InpMaxAtPrice=0`** : plafond d'ordres par prix, ici à 0 (les valeurs utiles vont 1..10) — à relier au maximum observé de **2 tickets par côté/prix**.

## 3. Le menu « Protection » : le vocabulaire des mécanismes

Capture du menu déroulant (preset GOLD ALL, protection auto) :

| Option | Légende affichée par le robot |
|---|---|
| Auto | best for this preset |
| Off | original exits |
| **Smooth** | **earlier break-even** |
| Smooth + Guard | + half stop on piled-up orders |
| **De-Overlap** | **moves piled-up orders apart** |
| Max | Smooth + De-Overlap |
| Max + Guard | Max + half stop on piled-up orders |

Ce petit lexique recoupe plusieurs observations déjà mesurées :
- **Smooth = seuil de rentabilité avancé.** Cohérent avec `InpBeOnTick=true` et les `position modified [...]` (restes de break-even) vus dans l'attribution.
- **De-Overlap = écarte des ordres empilés.** C'est le candidat le plus proche de notre « annulation puis reposage plus à l'intérieur » (`REPLACEMENT_PROTOCOL.md`). **Mais le run analysé est en Smooth, où De-Overlap n'est pas actif** : l'asymétrie mesurée provient donc plutôt de `InpStaleSweep` ou de la marge, pas de cette option.
- **Guard = demi-stop sur les ordres empilés.** Piste pour les stops resserrés relevés à la seconde de remplissage (attribution).

⚠️ Ces légendes sont **déclaratrices** (texte d'UI). Elles orientent l'hypothèse ; elles ne prouvent pas le code.

## 4. Les 20 presets : 18 stratégies + 2 portefeuilles

Le panneau Strategy Rank et le sélecteur listent exactement les mêmes 20 noms :

**Stratégies (18)** — classées sur 14 jours (2024.01.26–2024.02.08) : Combo Scalper (+627), Hoggy Scalper (+492), G-Host Scalper (+376), UBS Scal C Plus, V3-Triple-V2, Combo Reaper, UBS Scalp C, Combo Reaper Plus, Titan Scalper, F-Dual, Combo Beast, HiWR-V3, HiWR-V2 PICK, V2-Legacy, V3-A-Dual, F90 Twin, Combo Safe, Combo Safe Plus.

**Portefeuilles (2)** — GOLD ALL V2, GOLD ALL ; « several presets in one, shown apart ».

Le sélecteur de preset emploie les mêmes noms (V2 Legacy, HiWR v2/v3, V3 Triple v2, V3 A-Dual, F-Dual, Combo Safe/Beast/Reaper(+Plus), F90 Twin, UBS Scalp C(+Plus), G-Host/Titan/Hoggy/Combo Scalper) plus les deux portefeuilles.

Conséquence : **GOLD ALL est un portefeuille**, pas une stratégie. Combo Scalper (Mode 38) en est un composant. Comparer les profits de GOLD ALL à notre clone de Combo Scalper seul n'aurait donc pas de sens.

## 5. Ce que cela change pour la suite

1. Nos chiffres (niveaux, armement, carnet) décrivent **une seule** des 18 stratégies. Généraliser suppose de comprendre comment les 81 magics se répartissent.
2. La question du carnet se reformule avec les bons mots : **quand `InpStaleSweep` retire-t-il un ordre, et quelles poses sont refusées par la marge** (`Skip ORDER_TYPE_... not enough free margin`) ? Le plafond `InpMaxAtPrice` et l'option `De-Overlap` sont des leviers nommés à tester séparément.
3. La table complète `Mode → nom` reste à établir. Le journal vérifie **38 = Combo Scalper**, **36 = Titan Scalper** et **37 = Hoggy Scalper** ; **35 est retiré et redirigé vers UBS Scalp C Plus**. Les tests isolés rattachent les magics observés à leur preset ([décomposition](DECOMPOSITION_SCALPERS.md)) : Titan = 962/963, Hoggy = 945–953/959, UBS = 987/988/989.

## Reproduction

Les sources restent locales et hors ligne :

```sh
# Confirmer le mode et la plage de magics des runs Gold Beaver
grep -a "\[Mode\] using input Mode" \
  "$HOME/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5/Tester/Agent-127.0.0.1-3000/logs/20261206.log"

# Lire le preset (UTF-16)
iconv -f UTF-16 -t UTF-8 "$HOME/Downloads/Gold Beaver.set" | tr -d '\r'
```
