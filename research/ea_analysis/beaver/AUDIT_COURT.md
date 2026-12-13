# Gold Beaver, du 3 novembre au 4 décembre 2026 : qu'est-ce qui est reproductible ?

**Verdict : plusieurs décisions sont reproduites sans erreur sur l'échantillon ; le robot complet ne l'est pas.** Testeur hors ligne GOLD.pro M15, Mode 38. Novembre est utilisé pour l'identification ; la semaine suivante vérifie les règles sans nouveau réglage. Ces deux segments avaient déjà servi à la recherche. Les cotations d'octobre servent uniquement à initialiser les indicateurs. L'analyse n'utilise ni le binaire ni des opérations sur compte.

## Le vrai test : construire nos propres ordres

Le [rejeu autonome](short_clone.py) commence chaque segment sans position, sans pending, avec 10 000 USD. Il calcule ses niveaux, décide, dimensionne ses propres ordres, réserve sa marge, gère les touches et les sorties. Les tickets natifs ne servent qu'à l'identification en novembre et au score, jamais à déclencher des décisions dans le rejeu. Périmètre comparable : les entrées sur stop, et leur P&L de prix aux volumes de chaque stratégie. Les entrées au marché de l'original ne sont pas incluses. Pas de frais, swap ou slippage supplémentaires ; modèle synthétique du testeur uniquement.

| | Novembre (3–30) | Décembre (1–4) |
|---|---:|---:|
| Positions natives sur stop / simulées | 116 / 132 | 29 / 39 |
| Exécutions identiques (seconde, sens, prix, multiplicité ; pas le volume) | 62 | 18 |
| Placements identiques (minute, sens, SL/TP initiaux et prix) | 48 sur 296 natifs et 414 simulés | 13 sur 65 natifs et 102 simulés |
| P&L de prix natif sur stops / simulé | +5 768,03 / **+4 865,54 USD** | +926,40 / **+957,08 USD** |
| Même modèle sans le filtre de marge | +9 787,22 USD (192 positions) | +1 592,62 USD (53 positions) |

Pourquoi plus d'accords d'exécution que de pose ? Deux ordres créés à des heures différentes peuvent attendre au même niveau et se déclencher à la même seconde. Une clôture à proximité du même P&L ne prouve pas davantage une stratégie identique. Ce qui manque en premier lieu : **quand les sous-stratégies veulent réellement un ordre**, puis leurs règles de retrait et de clôture explicite. La version autonome n'imite pas encore les retraits pour marge intervenant *après* l'admission.

## Ce qu'on peut vérifier maillon par maillon

| Décision et informations fournies | Novembre | Décembre |
|---|---:|---:|
| Volume des pending, avec le solde réalisé natif | 296/296 | 65/65 |
| Admission : pending acceptés / refus `Skip` correctement classés, **tentatives et état antérieur fournis** | 296/296 et 451/451 | 65/65 et 93/93 |
| Exécution : vrais placements et retraits fournis ; première touche à la **seconde** | 116/116 ; 0 faux fill sur 180 retirés | 29/29 ; 0 sur 36 |
| Sortie à partir du vrai fill et bracket : même seconde, prix au centime et motif, modèle en deux temps | 93/136 | 22/33 |
| Même critère de sortie, simple suivi 0,03 % | 8/136 | 1/33 |

- **Lot.** `arrondi(solde réalisé × 0,0000116 ; 2 décimales)` explique même la variation de 0,12 à 0,19 lot en novembre. Ainsi, sur 10 000 USD, `0,116` donne **0,12 lot**. Ce test porte sur les ordres stop, avec `Inp_Lot_Percent=11.6`. Il ne dit pas que l'EA risque 11,6 % de son capital au SL. Le solde simulé remplace le solde natif dans le rejeu autonome.
- **Marge.** Besoin ≈ `prix × 100 oz × lots × 5 %`. Valoriser les pending aux prix demandés et les positions ouvertes à leur entrée, ajouter le profit latent à la marge libre. Une formulation compatible avec tous les cas testés : `max(réservation du côté demandé + besoin du nouvel ordre, réservation opposée) ≤ marge libre`. Le modèle « même côté seulement » laisse passer 7 vrais refus en novembre ; la somme des deux côtés rejette à tort 181 vraies poses. Les quatre montants recalculés (besoin, réservation achat/vente, marge libre) sont chacun à ≤0,10 USD dans les 451 + 93 messages de refus. Ceci porte sur demandes observables ; ces messages peuvent inclure des tentatives au marché, et plusieurs refus à la même seconde ne sont pas des décisions indépendantes. Le journal attribue **131 des 180** et **17 des 36** retraits de pending explicitement à la marge, pas à l'obsolescence du niveau.
- **Chemin des prix.** À `:00/:20/:40/:59`, la convention bougie haussière → O-L-H-C, baissière → O-H-L-C (doji classé avec les haussières) reproduit 227/227 puis 45/45 couples bid/ask distincts des requêtes aux instants observés. Aux secondes discriminantes `:20`/`:40`, le bid est exact 57/57 puis 8/8, contre 31/57 puis 3/8 pour O-H-L-C uniforme. L'ask est construit avec le spread de la M1. Ce résultat porte sur les ticks synthétiques de ces runs, pas sur toutes les minutes du marché réel. Les 36 retraits de décembre sont 36 **tickets**, pas 36 niveaux distincts : on préserve les doubles et on ne cumule pas les répétitions du testeur.
- **Sortie.** Pour les IDs de stratégie (magics) 987/988/989, les 62 éditions au tick du fill de novembre sont toutes à **3,00 USD du côté de clôture** ; en décembre les 15 éditions à ce tick le sont aussi. Ensuite, pour 989, la distance de l'extrême *depuis le fill* au nouveau stop est exactement 0,80 USD pour 19/19 éditions post-fill en novembre ; pour 987/988 elle varie. Le modèle par phases reproduit 127/172 éditions natives (168 proposées), puis 26/32 (35 proposées). Il ne clôt pas une position de novembre et ne prédit pas les sorties discrétionnaires/explicites au marché. Le magic 963 reste notamment non identifié. L'existence du champ `inp_trailing_pct` n'établit pas l'universalité d'un trailing à 0,03 %.
- **Niveaux et cadrage horaire.** Sur les signatures à pivot H1/H4 (hors 3/10), en donnant l'heure et la signature, le modèle de prix préexistant est exact sur **61/74**, puis **7/9** placements (à ±5 centimes : 71/74 et 9/9). Les 74/74 puis 9/9 pending étaient en avant du côté exécutable de ≤6,75 USD. Proposer à chaque arrivée dans cette bande retrouve 57/74 puis 7/9 *sans l'heure native*, mais produit respectivement **1 160 puis 298 faux signaux**. Ignorer les répétitions d'un prix réduit les faux positifs, en manquant aussi des poses réelles : 26 accords sur 79 propositions, puis 6 sur 24. Sur 3/10 le modèle M5 avec trois emplacements et horloges H1/M30 ne retrouve que 39/222 puis 9/56 poses. C'est un problème de **sélection des occasions**, même quand le prix proposé est juste.

## Pourquoi le « +5 944 vs +5 997 = reproduit » était faux

Contre-expertise indépendante, confirmée par ventilation de l'ancien `month.py` avec les IDs d'ordres natifs : les **+5 944,44 USD** comprenaient **+3 850,20** issus de **141 tickets en réalité annulés** et **+2 094,24** des 116 vrais tickets exécutés. 137 faux fills interviennent dans une M1 commençant après le retrait ; quatre dans la minute du retrait. L'ancien code utilisait le lot 0,12 pour tous et une borne commune débordant jusqu'au 1er décembre. Le rapport incluait aussi 20 entrées marché. Ni l'accord de 0,9 % ni le choix du chemin qui le donnait ne validaient les trades. Les chiffres antérieurs sont conservés comme témoin d'erreur.

Le bilan **toutes positions** sur novembre se réconcilie sans résidu : **+2 728,17 USD** sur 77 entrées 3/10, **+3 039,86 USD** sur 39 autres stops, **+228,53 USD** sur 20 marchés. En décembre, P&L de prix du testeur +945,71 ; l'export par ticket ajoute −20,80 de commissions, soit +924,91. Ne pas comparer ces deux conventions.

## Choix de recherche, limites et reproduction

Deux questions distinctes : (A) les décisions du courtier/testeur se reproduisent-elles si on connaît la demande ? (B) notre programme peut-il produire cette demande sans consulter le journal ? Trois groupes d'expériences retenus : audit des exécutions/risque, sorties par phases, puis entrées autonomes/assemblage. Priorité indicative (impact, preuves, testabilité, faisabilité, nouveauté, réversibilité sur 5 ; poids 25/25/20/15/10/5) : audit 5/5/5/5/3/5 = 96/100 ; phases 5/4/5/4/4/5 = 90/100 ; autonomie 5/3/5/4/4/5 = 85/100. Ce sont des priorités, pas des probabilités.

Hypothèses mises en concurrence : témoin sans trailing et lot fixe ; suppression du filtre de marge ; budgets côté seul, somme ou maximum ; inversion du chemin intra-minute ou orientation selon la bougie ; écart au cours courant ou à l'excursion depuis le fill ; trailing uniforme ou par magic ; mémoire d'un prix par séance ou par run ; horloges M15 ou H1/M30 ; séparation »demande« / »service« du carnet (files d'attente), rapprochement pièce par pièce (audit comptable), horodatages comme sonde du simulateur (instrumentation). Les tests et résultats négatifs sont conservés. Une corrélation sur des ordres grouppés ou une règle compatible sur ce seul instrument ne révèle pas le code interne ; deux magics (950 et 953) partagent même la signature vente 1,80/16. Une validation prospective reste distincte de cette analyse.

Depuis `calibrain-harness`, avec les sources locales et le cache M1 figé :

```sh
.venv/bin/python -B -m research.ea_analysis.beaver.short_audit --verify
.venv/bin/python -B -m research.ea_analysis.beaver.short_margin --verify
.venv/bin/python -B -m research.ea_analysis.beaver.short_phases --verify
.venv/bin/python -B -m research.ea_analysis.beaver.short_pivots --verify
.venv/bin/python -B -m research.ea_analysis.beaver.short_clone --verify
```

Sources : `Tester/Agent-127.0.0.1-{3000,3001}/logs/20261207.log`, exports `Bober_GOLD.pro_Mode38_r01_{Trades,Settings}.csv`, rapport `gb_month_2026_11.htm`, HCC figé dans `data/research-lab/beaver_pending/2026.hcc`. Dernier run achevé de chaque période, tickets distincts ; 272 et 66 deals rapprochés. Protocoles et artefacts : [audit](MICRO_PROTOCOL.md), [phases](MICRO_PHASES.md), [marge](MICRO_MARGIN.md), [pivots](MICRO_PIVOTS.md), [assemblage](MICRO_AUTONOME.md) · [détail par ticket](results_short_phases.json) · [comparaison autonome](results_short_clone.json).
