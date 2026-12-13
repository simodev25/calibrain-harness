# Combo Scalper décomposé : quel magic appartient à quel scalper

Trois presets testés séparément, `GOLD.pro` M15, OHLC M1, lot fixe 0,01, `InpShowLogs=true`, dépôt simulé 10 000 $, levier 1:100, délai 100 ms, du **3 novembre au 1er décembre 2026**. Tests effectués par l’utilisateur ; audit en lecture seule côté MT5, aucun réglage du modèle changé à partir de ces tests.

## Modes vérifiés

| Mode chargé | Preset effectivement exécuté |
|---:|---|
| **35** | UBS Scalp C Plus, après bascule automatique depuis le mode retiré |
| **36** | Titan Scalper |
| **37** | Hoggy Scalper |
| **38** | Combo Scalper |

Pour `Mode=35`, la première ligne dit `35 (unknown)`, suivie de `[Mode] preset 35 was retired - switching to UBS Scalp C Plus`. Le CSV de configuration confirme `mode_name=UBS Scalp C Plus`. On ne déduit pas de ces lignes quel numéro sélectionnerait directement UBS sans bascule. Les trois tests permettent de rattacher les magics aux presets, conformément à la composition [décrite par le vendeur](https://www.mql5.com/en/blogs/post/781353), sans établir toutes leurs règles internes.

## Répartition des magics, novembre 2026

Comptes de positions exécutées par le journal et les CSV propres à chaque run ; le petit compte Combo vient de `passage_source.read_period`.

| Magic | Titan (36) | Hoggy (37) | UBS (via 35) | Combo (38) |
|---:|---:|---:|---:|---:|
| 909 (initialisation) | 1 | 1 | 1 | 1 |
| **945–953** | 0 | **60** | 0 | 39 |
| **959** | 0 | **5** | 0 | 0 |
| **962** | **17** | 0 | 0 | 12 |
| **963** | **7** | 0 | 0 | 7 |
| **987 / 988 / 989** | 0 | 0 | **86 (26 / 26 / 34)** | **77 (25 / 22 / 30)** |

- **Titan** porte la branche **962** (cassure du haut/bas de la veille, SL/TP 4/51) et la branche **963** (cassure d’un pivot, sans TP).
- **Hoggy** porte la famille **945–953** (ordres stop sur les extrêmes récents du graphique horaire) plus **959**.
- **UBS Scalp C Plus** porte **987 / 988 / 989**, les stops avec SL 3 $ et TP 10 $.

Le nombre du magic est donc un **identifiant de module interne**, partagé entre presets ; ce n’est pas le nom du preset.

## Hoggy : ce que le run montre

- **66 positions** : 1 micro-lot d’initialisation 909, puis 65 entrées. **65/66 sont déclenchées par un ordre stop** (une seule au marché), conformément au style « stop orders around recent highs and lows of the hour chart ».
- **71 placements** d’ordres stop, aux secondes `:40` des ticks synthétiques, le plus souvent **par grappes de 5** ; jamais les deux sens à la même seconde.
- Brackets initiaux : **1,80/16, 1,90/15, 2,00/14, 2,00/15, 2,10/13, 2,20/14, 2,20/21, 2,30/14** — exactement les huit signatures décrites dans [BRANCHES.md](BRANCHES.md).
- Résultat du run isolé : net **+346,28 $** à 0,01 lot, PF **34,36**, 60/66 gagnants. Les P&L de Titan, Hoggy et Combo **ne sont pas comparables** entre eux : les tailles de lot et le carnet diffèrent.

## UBS : les mêmes positions dans les deux contextes, mais moins de reposes

- UBS place **138 ordres 3/10**, dont **86 exécutés**, **46 annulés en cours de test** et **6 annulés en fin de test**. Aucune annulation marquée pour marge et aucun refus journalisé. Les 87 positions du test incluent l’initialisation 909. Les deux passages du mode 35 ne sont pas deux échantillons indépendants ; on utilise le dernier passage et les exports qui lui correspondent.
- **77/77 positions 3/10 du Combo sont retrouvées dans UBS seul** par (magic, seconde d’entrée, sens, prix) : **25/25** pour 987, **22/22** pour 988, **30/30** pour 989. Pour ces 77 positions appariées, les **77 sorties** coïncident en seconde, prix et motif, et les **77 séquences de modifications de stop** coïncident en seconde/prix, y compris les séquences vides. C’est un rapprochement de deux exécutions natives, pas un score de notre prototype. Des 9 exécutions uniquement dans UBS, 3 proviennent de poses que le Combo avait aussi acceptées, puis annulées avant exécution ; les 6 autres n’ont pas de pose Combo concordante. Ne pas les attribuer toutes à la marge.
- **130 poses** concordent à la seconde, au sens et au prix, doublons compris, sur **138** dans UBS et **222** dans le Combo. Sur les **92 poses propres au Combo**, **89** suivent un retrait marqué pour marge au **même sens et prix** dans les **15 minutes** précédentes. Le compte conserve son résultat même si l’on permute les appariements possibles entre doublons. Cela ne prouve pas un lien causal ticket à ticket ni l’origine des trois autres écarts, mais montre pourquoi la comparaison à 222 poses mélange sélection d’un niveau et reposes liées au carnet. Les tests diffèrent aussi par le lot et le preset de protection Auto ; ils n’isolent pas la marge comme unique variable.

## Ce que la décomposition règle

Les trois presets sont maintenant attribués sur ce mois. Pour reprendre l’étude de la décision de poser un ordre 3/10, utiliser **les 138 poses d’UBS seul** comme premier témoin, garder le Combo pour le contrôle d’interaction et de marge. On ne conclut pas du seul nombre de positions qu’un signal Hoggy manquant dans le Combo a été refusé pour marge.

**Audits sur ce témoin** : [décision de pose et revues 989 / 987–988](UBS_ISOLE_POSES.md) ; [transfert des règles de sortie sur 86 positions](UBS_ISOLE_SORTIES.md). Une revue strictement H1 pour 987/988 ne suffit pas.

## Ce qui reste ouvert

- La **règle d’entrée exacte de Hoggy** (quel pivot, quel décalage, quand réarmer) n’est pas identifiée ; on ne fait ici que rattacher ses magics et ses brackets.
- Le **déclencheur autonome** des trois modules UBS et la règle précise d’annulation/replacement restent à identifier sur le nouveau témoin.
- Les ordres Hoggy **959** et la logique de regroupement (`De-Overlap`) ne sont pas expliqués.
- Aucun de ces runs ne prouve la production autonome du **Combo** entier, ni les sorties en conditions réelles.

## Sources scellées

- Titan, novembre : `Tester/Agent-127.0.0.1-3000/logs/20261207.log`, lignes **102982–103269** ; `run_digest` `b69853de2c4abde38690b7d5d680087a697e393da8a0f697c91fb79acb984257`. Voir [audit Titan](TITAN_MODE36.md).
- Hoggy, novembre : même journal, lignes **103297–104045** ; `run_digest` `f49c34bc4b9785441ba88c77b56265bd83ed5f0481e87484782e28f5619ef4a7`.
- CSV Hoggy `Bober_GOLD.pro_Mode37_r01_Trades.csv` : `2f96185b370a1027b03046aa5232c41816928425e8afa028bc77f565e4cbf45e`. Copies figées dans `data/mode37_2026_11/`.
- UBS, novembre : même journal, lignes **105179–106267** ; `run_digest` `dbaf3bae0eccb2bed43e838d6b578bf15e4dd3b0f90c8e67dbbacfdf5916d255`. Premier passage, lignes 104061–105146 : `882962d0edf024e1ccc0ad1dd3b93bce05eb0cb2a0c19a7c7d86203bd9fb0ce5`.
- CSV UBS `Bober_GOLD.pro_Mode35_r01_Trades.csv` : `3f2dcfa7c28f5b40d9f85ef5f7ab8459ab0383a0548f27e5a1291ecffcd1e5cf` ; `Settings.csv` : `8493c765a3254488e9bec32377e2691b90540fd927848f120fce2f706277b451`. Copies figées dans `data/mode35_2026_11/`.
