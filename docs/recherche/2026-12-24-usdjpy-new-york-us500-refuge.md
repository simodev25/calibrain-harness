# USD/JPY New York : confirmation refuge par US500 écartée

**Décision : ne pas ajouter de branche NY.** Vendre USD/JPY après une
baisse de `US500.pro` de 09 h 30 à 10 h New York fait mieux que l'achat
inverse sur les mêmes signaux. Mais la vente échoue après frais sur
l'ensemble et devient négative sur le second bloc même avant surcharge.

| Testeur MT5, mêmes 113 signaux | Net USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|
| Vente USD/JPY après baisse US500 | +168,72 | 1,06 | 8,82 % | −322,13 |
| Achat USD/JPY après la même baisse | −639,61 | 0,74 | 10,29 % | −1 090,58 |

| Bloc | Trades par passe | Vente : net / PF / stress | Achat : net / PF / stress |
|---|---:|---:|---:|
| 2023–2024 | 42 | +491,54 / 1,55 / +312,80 | −567,81 / 0,51 / −740,87 |
| 2025–22/12/2026 | 71 | −322,82 / 0,81 / −634,93 | −71,80 / 0,94 / −349,71 |

La meilleure vente, le **6 septembre 2024**, vaut **+273,22 USD**. Sans
elle, la passe donne **−104,50 USD, PF 0,96**. Ce diagnostic ne remplace
pas le résultat de référence. L'association étudiée empiriquement entre
baisse des actions et yen fort ne démontre pas qu'il reste un mouvement
exploitable après notre entrée à 10 h.

## Données et rapprochement

Testeur isolé du **01/01/2023 au 23/12/2026 exclu**, dernier tick joué le
22/12/2026 à 23:59:58 serveur, 10 000 USD fictifs. MT5 rapporte **99 % de
ticks réels** et 285 599 539 ticks USD/JPY par passe. `US500.pro` est le
CFD broker utilisé comme signal sur deux M15 clôturées, pas un actif
tradé. Seuil −0,30 %, stop 20 pips, pas de TP, sortie après une heure,
risque nominal 0,50 % dans le Testeur ; aucune annonce utilisée.

Sur 1 037 journées observées, 9 sans cotation d'entrée conforme et 6
sans deux barres US500 conformes ; 909 sans signal. Les **113 signaux**
sont identiques en date et cotation de décision ; seul le sens est inversé.
Aucun ordre refusé. Les 226 trades ont été rapprochés, avec leurs tailles,
leurs clôtures et les soldes. Les champs internes du vérificateur intitulés
`continuation` désignent ici le mode inverse, pas une troisième passe.

Pas de nouveau réglage à partir de ces résultats, aucune combinaison
Tokyo + NY ni modification de Tokyo v0.1, du démo ou des **2 % partagés**.

[Protocole avant résultats](../superpowers/specs/2026-12-24-usdjpy-new-york-us500-refuge-design.md).
Preuves locales : `usdjpy-ny-us500-vZk0npAu/result-q72_s8on`
(`refuge.htm`, `inverse.htm`, journaux, trades, `metrics.json`,
configuration, sources et empreintes des données).
