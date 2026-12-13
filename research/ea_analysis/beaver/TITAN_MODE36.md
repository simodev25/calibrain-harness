# Titan Scalper seul (Mode 36) : les branches 962 et 963

Test effectué par l’utilisateur, `GOLD.pro` M15, du 23 au 31 octobre 2026 (fin exclusive), OHLC M1, délai 100 ms, 10 000 USD simulés, levier 1:100, lot fixe 0,01, `InpShowLogs=true` et `InpSmoothing=6` (Auto). Le journal confirme l’achèvement du test et `[Mode] using input Mode: 36 (Titan Scalper)`. Aucune action sur le terminal pendant l’audit.

## Ce que le test isole

**Titan est un preset autonome, pas le magic 962 seul.** Les sept positions du CSV sont **cinq 962**, **une 963** et **le micro-lot d’initialisation 909**. Le journal imprime 0,001 lot pour ce dernier, malgré l’arrondi `0.00` du CSV. Aucun placement en attente ni refus journalisé dans ce passage. Les sept cotations d’ouverture imprimées concordent avec le cache OHLC M1 épinglé.

| Demande, heure serveur | Magic dans Titan | Sens | SL initial | TP initial | Archive longue Combo Scalper |
|---|---:|---|---:|---:|---|
| 23 oct. 01:48:40 | 962 | Vente | 4 026,31 | 3 971,31 | Acceptée |
| 26 oct. 00:45:40 | 962 | Vente | 3 997,13 | 3 942,13 | Refus volume |
| 27 oct. 14:00:40 | 962 | Achat | 4 027,61 | 4 082,61 | Refus volume |
| 29 oct. 06:55:40 | 962 | Vente | 4 026,19 | 3 971,19 | Refus volume |
| 30 oct. 01:01:40 | 962 | Vente | 4 010,10 | 3 955,10 | Acceptée |
| 30 oct. 08:50:00 | 963 | Vente | 3 993,10 | — | Refus volume |

Les **six demandes** concordent à la seconde, au sens et aux protections initiales avec l’archive Mode 38 ; **quatre** étaient refusées pour volume dans cette archive et sont exécutées dans Titan. Ce n’est pas une intervention isolant le preset comme seul facteur : le lot et le carnet diffèrent aussi. Dans l’archive, un refus tarifé n’a pas de magic lisible ; l’identification est directe dans le CSV de Titan.

## Témoin du 26 octobre

Le modèle 962 existant (`day_breakout`, ask achat / bid vente, seuil 1 USD, une approche par sens de l’extrême du dernier jour coté) prédit sept demandes sur cette fenêtre. Le veto calendrier exploratoire retire la proposition du 28 octobre et laisse **cinq demandes retrouvées sur six propositions**. Le dernier surplus est l’achat du **26 octobre à 00:00:40** : haut bid du dimanche **4 004,34**, ask **4 003,56**, écart **0,78 USD**. Titan **n’achète pas non plus**, sans ordre en attente, sans position en cours et sans refus visible. Ce silence ne s’explique donc pas par l’occupation ou le budget des autres stratégies du Combo dans ce test. La vraie vente 962 de **00:45:40** reste présente. Fusionner les extrêmes du vendredi et du dimanche supprime l’achat candidat, mais supprime aussi cette vente ; ce n’est pas un correctif. On ne déduit pas le veto interne de l’absence d’une ligne de journal.

À entrée native et protections initiales données, `short_phases.staged` (suivi 0,80 USD, activation 1 USD, pas minimal 0,30 USD) retrouve les **5/5 sorties 962** en heure/prix/motif et les **3/3 modifications de SL**, sans modification supplémentaire. Le témoin 963 déjà documenté retrouve aussi la sortie de son unique position, conditionnellement à son entrée. Ces chiffres ne valident pas la production autonome des entrées ni le résultat en conditions réelles.

## Deuxième test, novembre : la branche 962 reproduite en isolation

Même preset Titan, `Mode=36`, `GOLD.pro` M15, OHLC M1, lot fixe 0,01, du **3 novembre au 1er décembre 2026**. Le journal confirme l’achèvement et `[Mode] using input Mode: 36 (Titan Scalper)`. **25 positions** : **1 micro-lot 909**, **17 × 962** et **7 × 963**. Aucun refus ni ordre en attente journalisé ; les 25 cotations d’ouverture concordent avec le cache M1 épinglé.

| Comparaison à la seconde et au sens | Résultat |
|---|---|
| Titan 962 (nov.) vs **archive longue Combo** 962 | **17/17, identiques** |
| Titan 962 vs modèle `day_breakout` **avec veto NFP/FOMC** | **17/17, aucune proposition en trop** |
| Titan 962 vs modèle **sans** veto calendrier | 18 propositions, la seule en trop est la **vente du 6 nov. 02:30:20** (jour NFP) |
| Titan 963 vs Combo exécuté (nov.) et vs archive 963 | **7/7, identiques** |

C’est le premier résultat **autonome** où une branche est reproduite sans lui fournir les tickets natifs : Titan seul, avec ses propres signaux, égale à la fois le modèle théorique et l’archive du Combo. Le seul écart du modèle brut est exactement l’une des dates NFP, ce qui soutient le veto calendrier comme mécanisme réel plutôt que comme ajustement.

Le petit compte Combo n’avait **exécuté que 12 des 17** demandes 962 de novembre. Les cinq manquantes (`04 nov. 06:34:40`, `11 nov. 15:37:40`, `18 nov. 01:23:40`, `26 nov. 03:20:40`, `27 nov. 03:05:40`) réapparaissent ici : dans le Combo elles étaient bloquées par la concurrence de marge des autres stratégies, pas absentes du signal. Avec les deux de décembre, cela reforme les **sept intentions** déjà documentées.

**Portée.** Ce test isole Titan des deux autres scalpers du Combo (le signal est propre au preset), mais Titan **n’est pas la 962 seule** : il porte aussi la 963. Il ne prouve pas la reproduction autonome du **Combo** entier, ni la règle d’exécution et de sortie en conditions réelles. Le témoin d’octobre garde son unique silence non expliqué (**26 oct. 00:00:40**).

## Sources scellées

- Octobre : `Tester/Agent-127.0.0.1-3000/logs/20261207.log`, lignes **102819–102954** incluses ; `run_digest` : `35228334ee0729c9e8d7259d285d3705e141d88015e877044c7f1f9e0cab3b35`.
- Novembre : même journal, lignes **102982–103269** incluses ; `run_digest` : `b69853de2c4abde38690b7d5d680087a697e393da8a0f697c91fb79acb984257`.
- CSV `Bober_GOLD.pro_Mode36_r01_Trades.csv` — octobre `3ac6d33414f2dfa9de9523308cbaaebef6dc3c196cabc08bc09e3599742d3cfe`, novembre `bbd8528ca75cd47a10498a5466847eaac59b224cc4d749270c7023a57d5f8aff`. Copies figées dans `data/mode36_2026_10/` et `data/mode36_2026_11/`.
- Archive longue OHLC Combo : agent 3001, `20261206.log`, lignes 13821–484584, voir [audit A/B](REESSAIS_963_AB.md). Aucun nouveau réglage du modèle à partir de ces tests.
