# EUR/USD — le spread affiché s’élargit autour des publications américaines d’emploi

**Chez OANDA TMS démo, le 95ᵉ centile du spread des cinq premières minutes augmente à chacune des 22 publications par rapport à l’avant-annonce.** Sur les **8 dates avec un témoin** au même jour de semaine et à la même heure sans annonce concurrente identifiée, le surcroît médian de ce centile est de **+0,70 pip** (IC descriptif à 95 % par publication **[+0,60 ; +0,90]**), positif **8 fois sur 8**. C’est un constat de liquidité cotée. Les **12 paires de dates exigées n’ont pas été atteintes** : l’effet matériel ne franchit donc pas le critère complet du [protocole](PROTOCOL.md).

### Comparaisons en pips de spread plein

| Contraste, poids égal par publication | Dates | Médiane des différences | IC descriptif 95 % | Dates en hausse |
|---|---:|---:|---:|---:|
| **Primaire : p95 après annonce − p95 après l’heure témoin** | **8** | **+0,70** | **[+0,60 ; +0,90]** | **8/8** |
| P95 après annonce − p95 avant la même annonce | 8 appariées | +0,80 | [+0,60 ; +0,90] | 8/8 |
| Écart précédent moins la variation avant/après du témoin | 8 | +0,80 | [+0,60 ; +0,90] | 8/8 |
| Spread médian après annonce − spread médian au témoin | 8 | +0,20 | [+0,10 ; +0,40] | 8/8 |
| P95 après − avant, toutes les publications | 22 | +0,80 | [+0,70 ; +0,90] | 22/22 |

La **queue** de la distribution s’élargit davantage que le spread typique. Sur les 8 paires, la médiane des p95 post-annonce est **1,00 pip** contre **0,30** au témoin ; celle des spreads médians est **0,35** contre **0,20**. Les médianes des différences appariées ne sont pas forcément les différences des deux médianes. Pour 100 000 EUR, 0,70 pip de **fourchette entière** représente 7 USD ; ce n’est ni une économie constatée ni le coût certain d’un ordre. Le signe primaire est stable en 2025 (3/3, +0,60 pip médian) et en 2026 (5/5, +0,90). La sélection stricte des témoins privilégie certaines dates ; l’IC sur huit événements n’intègre pas ce biais possible.

La base avant annonce est `[−10,−5 min[`, distincte des dernières minutes d’attente. Sur les 22 annonces, les médianes des p95 par fenêtre sont **0,30** à −10/−5 min, **0,70** à −5/0, **1,05** à 0/+5, puis **0,40** à +5/+10 min. L’élargissement commence donc souvent *avant* l’heure officielle et s’atténue dans les cinq minutes suivantes. L’écart au témoin ne sépare pas la contribution de la statistique américaine de celle d’une autre publication simultanée.

### Les 22 publications et leur couverture

Toutes les dates ci-dessous sont des **diffusions effectives**, à 08:30 heure de New York ; heures UTC calculées par date. Sources : [index des communiqués BLS](https://www.bls.gov/bls/news-release/empsit.htm), calendriers [2025](https://www.bls.gov/schedule/2025/home.htm) et [2026](https://www.bls.gov/schedule/2026/home.htm). Chaque URL d’archive individuelle est dans [`calendar.json`](calendar.json). Le rapport de septembre 2025 est paru le jeudi 20 novembre ; celui d’octobre 2025 n’a pas été publié. Le vendredi saint 3 avril 2026, une publication réelle a eu lieu. Le 4 décembre 2026 du [pilote de sorties](../DIRECTOR_PILOTS.md) est hors période.

`—` : pas de témoin conforme dans les quatre semaines de part et d’autre. Toutes les annonces ont des ticks utilisables, y compris celles sans témoin. Valeurs : **p95 de spread en pips**. Les titres concomitants mentionnés sont des exemples, pas un inventaire des nouvelles non programmées.

| Annonce (UTC) | Témoin (date locale) | Avant | Après | Après témoin | Δ primaire | Contexte concomitant notable |
|---|---|---:|---:|---:|---:|---|
| 2025-01-10 13:30 | 2025-01-03 | 0,2 | 1,0 | 0,2 | +0,8 | Emploi canadien |
| 2025-02-07 13:30 | — | 0,3 | 0,8 | — | — | Emploi canadien |
| 2025-03-07 13:30 | — | 0,3 | 1,2 | — | — | Emploi canadien |
| 2025-04-04 12:30 | — | 0,4 | 1,3 | — | — | Emploi canadien |
| 2025-05-02 12:30 | — | 0,4 | 1,5 | — | — | |
| 2025-06-06 12:30 | — | 0,4 | 1,2 | — | — | Emploi canadien |
| 2025-07-03 12:30 | — | 0,3 | 1,9 | — | — | Commerce extérieur US/CA, demandes d’indemnisation US |
| 2025-08-01 12:30 | — | 0,3 | 1,4 | — | — | |
| 2025-09-05 12:30 | — | 0,3 | 1,3 | — | — | Emploi canadien |
| 2025-11-20 13:30 | 2025-11-13 | 0,2 | 1,0 | 0,4 | +0,6 | Fed de Philadelphie, demandes d’indemnisation US ; publication retardée |
| 2025-12-16 13:30 | 2025-12-09 | 0,3 | 0,9 | 0,3 | +0,6 | Ventes au détail US |
| 2026-01-09 13:30 | 2026-01-02 | 0,3 | 0,9 | 0,3 | +0,6 | Emploi canadien, logement US ; témoin juste après le Nouvel An |
| 2026-02-11 13:30 | 2026-01-28 | 0,3 | 1,2 | 0,3 | +0,9 | Diffusion un mercredi |
| 2026-03-06 13:30 | 2026-03-27 | 0,3 | 1,3 | 0,3 | +1,0 | Ventes au détail US ; passage à l'heure d'été entre l'annonce et son témoin |
| 2026-04-03 12:30 | 2026-05-01 | 0,4 | 1,3 | 0,4 | +0,9 | Vendredi saint ; témoin le 1er mai, férié dans plusieurs pays européens |
| 2026-05-08 12:30 | — | 0,3 | 1,1 | — | — | Emploi canadien |
| 2026-06-05 12:30 | — | 0,3 | 1,0 | — | — | Emploi canadien |
| 2026-07-02 12:30 | — | 0,3 | 1,0 | — | — | Demandes d’indemnisation US |
| 2026-08-07 12:30 | — | 0,3 | 0,8 | — | — | Emploi canadien |
| 2026-09-04 12:30 | 2026-09-18 | 0,2 | 0,9 | 0,3 | +0,6 | Emploi canadien |
| 2026-10-02 12:30 | — | 0,2 | 1,0 | — | — | |
| 2026-11-06 13:30 | — | 0,3 | 0,9 | — | — | Emploi canadien |

**Pourquoi seulement huit témoins ?** L'appariement avant scores a rejeté **90 créneaux candidats** des 14 dates sans témoin pour une publication simultanée dans les pays retenus ; les autres candidats étaient un autre jour d’emploi (11), fériés (8), déjà utilisés (2) ou hors période (1). Ce sont des essais de dates, pas 112 dates nécessairement distinctes. L’emploi canadien et les indicateurs canadiens du vendredi, ainsi que les annonces américaines (PCE, prix, logement, ventes, demandes d’indemnisation du jeudi), rendent les témoins sans annonce rares. Les 22 publications sont corroborées par le calendrier secondaire ; 135/136 journées calendaires candidates distinctes exploitables (26 décembre 2025 non vérifiable, jamais traité comme calme). Aucune extension des dates ou relaxation des critères. Les bulletins agricoles de l’USDA sont autorisés au témoin ; aucune garantie d’absence d’annonces non répertoriées ou de nouvelles imprévues.

### Données et reproductibilité

- `EURUSD.pro` du compte **démo OANDATMS-MT5**, identifiant pseudonymisé rapproché du livre du projet. Ticks Bid/Ask historiques natifs (`COPY_TICKS_INFO`), conversion `Europe/Warsaw` côté courtier, distincte de `America/New_York` pour l’événement. Compte, affichage et permission de trading identiques avant/après lecture. **131 397 ticks** dans les 30 fenêtres analysées ; aucune transaction ni modification applicative.
- Grille régulière par seconde, dernier tick à ou avant l’instant (âge maximum 10 s), pas de pondération par nombre de mises à jour. **Aucune des 120 fenêtres de cinq minutes** ne descend sous 270 secondes valides sur 300. Les fenêtres primaires post-annonce et post-témoin sont complètes (**6 600/6 600 et 2 400/2 400**). Avant l'annonce, 2 secondes manquent dans la base et 6 dans l'attente ; 7 secondes manquent après +5 minutes chez les témoins. Les [mesures par fenêtre](events.json) gardent les comptes. Le p95 porte sur le temps coté échantillonné, pas sur un tick extrême ni sur le prix garanti d’une transaction. Profondeur, latence de réception et glissement réalisé non observés.
- Le seul correctif de calendrier, **avant toute mesure de spread**, reconnaît l’alias de source « Agricul Dept » pour un bulletin soja USDA déjà exempté au protocole. Le [premier calendrier](initial/calendar.json) et son empreinte sont conservés. Le correctif attribue le 3 janvier au 10 janvier 2025 et remplace, pour le 20 novembre 2025, le 6 par le 13 novembre selon l’ordre initial. Le calendrier final est gelé avant les deux nouvelles requêtes ; 28 fenêtres natives identiques sont réutilisées. Pas de choix d’après les résultats, y compris pour ces deux témoins.
- Fichiers : [protocole](PROTOCOL.md), [extrait officiel](bls-index-extract.md), [calendrier secondaire : URL, empreinte et libellés](secondary-calendar.json), [appariements et exclusions figés](calendar.json), [capture native](native.json), [ticks](quotes.jsonl.gz), [scores](scores.json), [sommes de contrôle](SHA256SUMS). Les intervalles rééchantillonnent **les dates entières** (20 000 tirages, même paire conservée), jamais les secondes. Le contrôle indépendant reconstruit la grille par balayage chronologique et reconstitue l’IC primaire.

Reproduction hors ligne depuis le dépôt :

```sh
cd research/global_audit/macro_cost
shasum -a 256 -c SHA256SUMS
python3 freeze_calendar.py
python3 score.py
python3 verify.py
```

`capture.py` est le lecteur facultatif à exécuter avec le Python de l’environnement du projet et le SDK/terminal démo d’origine. Les archives demeurent la référence si le fournisseur révise son historique. **Aucune donnée de cette étude ne permet de dire si sortir avant une publication ou retarder une entrée améliore le P&L.**
