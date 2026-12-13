# USD/CAD 2025 — le seuil de danger réduit les pertes observées, sans valider la protection

**Décision : fermer cette piste selon le critère préétabli.** Sur **70 entrées appariées et 16 semaines**, le gain moyen est de **+0,0751 R** par entrée, mais son IC descriptif à 95 % **[−0,0097 ; +0,1513]** inclut zéro. Les minima d'effectif (>40, sur ≥8 semaines) et le test de glissement (+0,0467 R par entrée sous stress) passent. La borne basse strictement positive exigée manque. Ce résultat suffisamment couvert n'établit ni une protection reproductible, ni l'absence de tout effet ; aucun des soldes n'est positif.

| Même cohorte, 2 juin–21 septembre 2025 UTC | P&L cumulé en R | P&L cumulé en CAD¹ | Gain apparié total | Gain R / entrée [IC hebdomadaire à 95 %] |
|---|---:|---:|---:|---:|
| Stop / objectif / échéance | −50,4802 | −8 772,42 | — | — |
| Idem + danger direct ≥50 | −45,2261 | −7 986,31 | +5,2541 R | +0,0751 [−0,0097 ; +0,1513] |
| Idem + danger, stress +1 bp sur sorties réflexes | −47,2125 | −8 329,97 | +3,2677 R | +0,0467 [−0,0333 ; +0,1178] |

¹ 100 000 USD de nominal fixe par entrée, sans réinvestissement : un long rapporte `100 000 × (prix de sortie − prix d'entrée)` CAD, signe inverse pour un short. Le gain observé est de **786,11 CAD** en base et de **442,46 CAD** sous stress. Il s'agit de P&L simulés, sans conversion en EUR. La somme en R compte une unité de risque initial propre à chaque trade ; elle n'est pas un rendement de compte. Bid/Ask exécutables et glissements du protocole inclus, frais explicites nuls par hypothèse.

## D'où vient l'écart ?

| Politique | Stops | Objectifs | Échéances | Réflexes |
|---|---:|---:|---:|---:|
| Référence | 36 | 3 | 31 | 0 |
| Danger (mêmes motifs sous stress) | 19 | 3 | 23 | 25 |

Le réflexe améliore 21 sorties, en dégrade 4 et en laisse 45 identiques. Sur les 16 semaines ISO, 10 améliorent le solde, 4 le dégradent et 2 ne le changent pas. Semaines 1–8 (36 entrées) : **+1,138 R** cumulés, **+0,369 R** sous stress ; semaines 9–16 (34 entrées) : **+4,116 R**, **+2,899 R** sous stress. Le détail par semaine figure dans [`scores.json`](scores.json). L'IC rééchantillonne les 16 semaines avec remise, en conservant ensemble les observations appariées d'une semaine ; différence totale / effectif des blocs tirés, 10 000 tirages, graine 23. Il porte sur les seuls chemins couverts.

## Échantillon et couverture avant scoring

- Première période retenue, **disjointe pour cette règle** des lots publiés d'avril à décembre 2026. La paire et les paramètres ont été choisis sur 2026 ; ce test chronologique au sein de 2025 est historique, pas prospectif. Aucun ajustement de seuil, d'heure, de dates ou de direction. Le [protocole](PROTOCOL.md) a été écrit avant toute extraction des prix 2025.
- Un créneau fixe à 14 h UTC les jours ouvrés, position dans le sens du mouvement de 13 h à 14 h sur **Last M15**. L'entrée ne dépend ni de la perte latente, ni du choc adverse, ni d'une future cotation. **80 créneaux → 79 signaux gelés** : une heure sans variation le 18 juillet, aucune entrée de remplacement. **70/79 (88,6 %) chemins admissibles**, 42 longs et 28 shorts. Pas d'agrégation avec les trois lots antérieurs.
- Neuf issues inconnues dans les deux bras : **4** chemins non encadrés, **4** sans premier tick d'entrée ou d'échéance dans les 2 s, **1** avec un trou de 63,275 s (1er septembre). Aucune imputation, même si une sortie aurait pu être observée avant la lacune. Au-delà de ces créneaux diurnes, aucune inférence sur réouvertures ou positions réellement prises par l'application.
- Lecture native `USDCAD.pro` Last, terminal connecté `OANDATMS-MT5`, mode démo, compte pseudonymisé comparé au périmètre du livre démo, horloge `Europe/Warsaw` (+2 h sur tout ce lot). **16 appels M15 → 7 680 clôtures ; 79 appels de ticks → 1 250 920 ticks**. Compte, sélection visible et permission du terminal identiques en début et en fin de chaque lecture, [barres](native-bars.json) et [ticks](native-quotes.json). Aucun ordre, appel modèle ou changement applicatif.

## Fidélité et reproduction

`reference.py` contient les fonctions **textuellement identiques** aux scripts cités. Pour chaque chemin admis, `replay` confirme la même entrée pour les deux bras ; `verify_multi.assess_path`, qui reconstruit indépendamment les sorties par index de ticks, retrouve les **140 instants et motifs de sortie** et les **70 P&L stressés**. Sur les 210 valeurs en R, l'écart absolu maximal mesuré entre les deux calculs est de **1,32 × 10⁻¹³ R au plus**. Les neuf rejets concordent également. Les stops à l'entrée et les chocs à chaque clôture ont été recalculés avec une seconde indexation des barres ; chaque choc n'est consommé qu'à sa clôture. Le stress modifie uniquement le prix des 25 sorties réflexes : 3 bp au lieu de 2, sans changer le tick ou le motif. Le calcul secondaire de l'IC retrouve les deux bornes.

Ordre observé le 6 décembre 2026 (UTC, horodatages locaux des artefacts) : **14:39:24** protocole ; **14:40:27** panneau scellé ; **14:40:36** fin d'archive des ticks ; **14:41:07** couverture scellée ; **14:41:38** scores. Les SHA-256 lient ces étapes, sans prétention à un horodatage externe. [Empreintes](SHA256SUMS), [entrées](panel.json), [couverture par chemin et empreinte des ticks décompressés par ligne](coverage.json), [sorties individuelles](scored.json).

Depuis la racine du dépôt, avec l'archive de ticks locale :

```sh
U=research/global_audit/usdcad
shasum -a 256 -c "$U/SHA256SUMS"
.venv/bin/python "$U/panel.py"
.venv/bin/python "$U/analyze.py" coverage
.venv/bin/python "$U/analyze.py" score
```

La seule archive de ticks est `data/global_audit_usdcad_2025/ticks.jsonl.gz` (9 275 397 octets, ignorée par Git ; SHA-256 `62cd1118a31f1aa9d5c2f0e088309f68d20edd1dd98f04777cf4ea8d063bed31`). Pour la reconstruire sur le terminal démo d'origine, avec cache vide, exécuter `.venv/bin/python "$U/capture.py" bars`, puis `panel.py`, puis `.venv/bin/python "$U/capture.py" quotes`, puis les deux commandes `analyze.py`. Une divergence avec les fichiers archivés arrête la vérification ; un historique révisé par le fournisseur n'est pas une reproduction exacte. `freeze_reference.py` vérifie la copie autonome des fonctions si les anciens scripts de recherche sont disponibles sous `data/analyses/`.
