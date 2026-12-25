# USD/JPY confirmé Nikkei : les TP et SL n'améliorent pas la sortie

**Décision : aucune variante exploitable.** Les 36 couples de stop (SL)
et cible (TP) ont été testés sur les **534 mêmes entrées**, au bid/ask,
avec la sortie au bout de 15 minutes conservée. Aucun couple n'améliore
le net agrégé du témoin sans protections, et **0/36** est positif avec
une friction supplémentaire de 1,7 pip, même dans un seul des deux blocs.

| Sortie | 2023–2024, net | 2025–oct. 2026, net | Total | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|
| Témoin : 15 min, sans TP/SL | +101,5 pips | −16,7 | +84,8 | −823,0 |
| **SL 25 / TP 16**, sélection prudente 2023–2024 | +46,7 | −90,4 | −43,7 | −951,5 |
| SL 25 / TP 30, meilleur net 2023–2024 | +74,7 | −55,7 | +19,0 | −888,8 |
| **SL 20 / TP 30**, meilleur couple sur toutes les dates, après coup | +74,5 | −34,8 | +39,7 | −868,1 |
| SL 20 seul, témoin sans TP | +76,0 | +12,9 | +88,9 | −818,9 |

Le choix prudent est classé sur la moins bonne des années 2023 et 2024,
sans consulter 2025–2026. Ses trois voisins directs restent négatifs sur
le contrôle et en stress. Son PF total est **0,97**, celui du meilleur
couple rétrospectif **1,02**. Le stop de 20 pips seul ajoute **4,1 pips sur
534 trades** et diminue le drawdown de solde en pips (184,0 → 154,4 pips),
mais son PF **1,05** et son net stressé ne justifient pas de le promouvoir.
Ce stop touche 14 trades. Aucun des 12 témoins avec une seule protection
n'est positif après la surcharge sur l'ensemble.

Rejeu Python sans ordre. Les 534 entrées du [test Nikkei](2026-12-23-usdjpy-tokyo-nikkei-confirmation.md)
et le témoin **+84,8 pips** ont été reproduits à l'identique. Six tests
synthétiques et un calcul alternatif ont rapproché les **26 166 sorties**
pour 49 configurations. Les TP sont crédités au prix demandé, les SL
intègrent un délai de 100 ms et le pire du prix au déclenchement et au
remplissage simulé. La surcharge de 1,7 pip est un stress, pas des frais
mesurés. Pas de dimensionnement, de drawdown d'équité ou de validation
FTMO. Les deux blocs ont déjà été étudiés. Aucun signal d'annonce, aucun
EA, aucun ordre, aucun changement de `VigiePartage2`.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-nikkei-optimisation-tp-sl-design.md).
Preuves locales : `usdjpy-nikkei-brackets-twVzPJBf` (empreintes des entrées
et des cotations, `protocol.md`, `grid.csv`, `exit-paths.csv`, `metrics.json`).
