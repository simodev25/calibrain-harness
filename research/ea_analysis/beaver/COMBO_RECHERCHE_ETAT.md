# Répliquer le Combo Gold Beaver — état de la recherche (session 2026-12-08)

## Ce qui a été construit et prouvé

### Pilotage testeur headless, y compris le Mode du vendeur

Découverte décisive : le fichier de config testeur accepte une section
**`[TesterInputs]`**. On peut donc fixer **n'importe quelle entrée** de l'EA du
vendeur en headless, notamment `Mode` (35 = UBS, 36 = Titan, 37 = Hoggy,
38 = Combo). Vérifié : `[Mode] using input Mode: 37 (Hoggy Scalper)` et
`Mode: 35 → UBS Scalp C Plus`. La recherche ne dépend plus de l'utilisateur.

Configs : `research/ea_analysis/tester_gb_m37.ini`, `tester_gb_m35.ini` (Mode via
`[TesterInputs]`). Runner générique : `run_ini.sh`.

> Piège documenté : le `.set` de profil (`MQL5/Profiles/Tester/Gold Beaver.set`)
> est **ignoré** par un run headless — seul `[TesterInputs]` compte.

### Extracteur de vérité terrain

`research/ea_analysis/beaver/gt_extract.py` lit les exports automatiques
`Bober_*_Trades.csv` (magic, sens, seconde, prix, motif). Tests :
`tests/test_beaver_gt_extract.py` (5 verts). Suite complète : **1 029 passés, 2
ignorés**.

### Datasets isolés frais (6 mois, 2026.06.01–2026.12.01)

- **Hoggy (Mode 37)** → `research/ea_analysis/beaver/data/gb_m37_2026/` :
  magics 945–953 + 959 (plus 909).
- **UBS (Mode 35)** → `research/ea_analysis/beaver/data/gb_m35_2026/` :
  magics 987 (173), 988 (171), 989 (262) (plus 909).

## Résultat de recherche mesuré cette session

**Règle de niveau UBS** testée sur les données fraîches : le prix du fill est
compatible avec **l'extrême des 96 M15 terminées ± (200 c pour 987, 100 c pour
988/989)**, à :

| magic | fill exact | taux |
|---|---:|---:|
| 987 | 151/173 | **87 %** |
| 988 | 149/171 | **87 %** |
| 989 | 195/262 | **74 %** |

### Rectificatif UBS : rapprochement pose → exécution par ticket

Le premier rapprochement cherchait la pose la plus récente de prix voisin.
Après une annulation ou avec deux ordres au même prix, rien ne garantissait
que c'était le bon ticket. Il ne permettait pas d'écarter le rôle du moment
de pose ni de désigner 96 M15 comme la bonne fenêtre native.

Sur le passage isolé Mode 35, du 1er juin au 1er décembre 2026, **1 337 poses**
concordent entre la section `Orders` du rapport HTML et le journal agent
(seconde, sens, lot, prix demandé, SL, TP, avec multiplicité). Les **606 ordres
exécutés** hors 909 sont ensuite recoupés par numéro de ticket entre captures
de pose, déclenchements, deals et CSV. Sur ces 606 cas, prix demandé = prix
d'exécution. L'ancre est le haut bid pour un achat, le bas bid pour une vente,
avec le décalage vers l'intérieur inchangé (200 c pour 987, 100 c sinon).

| Diagnostic conditionnel aux 606 ordres exécutés | 987 | 988 | 989 | Total |
|---|---:|---:|---:|---:|
| 96 M15 closes à l'exécution | 151/173 | 149/171 | 195/262 | 495/606 |
| 96 M15 closes à la pose | 158/173 | 157/171 | 177/262 | 492/606 |
| 48 M15 closes à la pose | 162/173 | 160/171 | 232/262 | **554/606** |
| 24 M30 closes à la pose | 162/173 | 160/171 | 232/262 | **554/606** |
| 12 H1 closes à la pose | 162/173 | 160/171 | 230/262 | 552/606 |

À 96 M15, passer de l'exécution à la pose récupère 29 accords et en perd 32 :
le moment de pose **change le diagnostic**. Les témoins d'environ 12 h se
valent ici ; le score ne départage pas la granularité et ne prouve ni le choix
du niveau avant la pose, ni le déclenchement. L'échantillon est limité aux
ordres exécutés ; **pas de changement du robot** sur ce seul résultat. Prochain
contrôle utile : les poses annulées et une fenêtre indépendante, en signalant
les magics non attribuables plutôt qu'en les devinant.

Sources (SHA-256) : rapport `GB_m35.htm`
`fa9a9c50e2a88ded3117b9fa72996e7b4888fc443c3d8a29a551f5059c12f881` ;
bloc `Tester/Agent-127.0.0.1-3001/logs/20261208.log`, lignes 56301–64468
(`run_digest` : `aab39e44c07f1082fe5e36bc680a4b35f31c0f72b4ffd0605e48c4e607f1d706`) ;
`data/gb_m35_2026/Bober_GOLD.pro_Mode35_r01_Trades.csv`
`c276331942a1bb0c44c6a5e143f29bb12c9f5c951632302bfdc767e1a5f053ee` ;
cache M1 épinglé `2026.hcc`
`06c3a52f384ca0725e3add0aa7a7379d74b3a4fbfb91f36d823d95f027309eba`.

**Hoggy** : testé sur les 296 fills des 6 mois frais. L'écart fill → pivot H1
confirmé le plus proche (forces 8 et 12) se situe entre **+200 et +284 c** selon
le magic — proche de la distance de SL du bracket (ex. 952 « 2,20/14 » → 221 c ;
948 « 1,80/16 » → ~190 c) — mais **aucun pivot unique ne se détache** et la
dispersion (~±0,5 $) subsiste. **La sélection du pivot reste non identifiée**,
confirmant le mur de la recherche antérieure : plus de données ne suffisent pas.

## Ce qui reste ouvert (le cœur du projet)

| Règle | État | Pourquoi c'est dur |
|---|---|---|
| **Hoggy — sélection du pivot + première pose** | non identifiée | aucune référence testée ne forme un cluster ; dispersion ±0,5 $ non refermée |
| **UBS — calendrier de pose (987/988)** | partiel (20 silences inexpliqués) | le déclencheur exact n'est pas observable |
| **Marge — priorité d'admission** | retrait résolu (103/103) ; **priorité non validée** | l'ordre entre requêtes simultanées dépend d'un état interne |

## Marge — admission : budget confirmé, priorité encore ouverte

Sur les 7 478 refus du run Combo 6 mois, la **règle de budget se vérifie** :
admettre une nouvelle requête si `max(réservation achat, réservation vente + besoin) ≤
marge libre`. Exemple `2026.06.01 11:33:20` : `max(8269.11, 7861.71+2693.72) =
10555.43 > 9999.89` → refus. Conforme au modèle connu.

Ce qui reste : la **priorité entre requêtes simultanées** (ex. `2026.06.03 07:59:40`,
trois ventes admises puis une refusée). La trancher exige d'attribuer chaque pose à
sa branche (le log de pose ne porte pas le magic) — travail en cours.

## Protocole de recherche (a) — état

Expériences discriminantes lancées cette session :

- **UBS / fenêtre d'ancrage.** Les sondes à l'heure d'exécution sont remplacées
  pour cette question par le test **à l'heure de pose, par ticket**, ci-dessus.
  Celui-ci favorise une fenêtre d'environ 12 h sur les 606 ordres exécutés,
  sans établir un sélecteur autonome.
- **Marge / admission.** Budget `max(résa achat, résa vente + besoin) ≤ marge libre`
  confirmé (frais, 7 478 refus). Reste la priorité ; prochaine expérience :
  attribuer chaque pose à sa branche (le log de pose ne porte pas le magic) pour
  reconstruire l'ordre d'admission.
- **Hoggy / pivot.** Mur reconfirmé ; prochaine expérience : back-solve du pivot par
  cas et recherche d'un sélecteur (âge, non-cassé, côté).

## Verdict honnête

**Un clone fidèle du Combo n'est pas livrable en une session.** Ce n'est pas un
travail de portage : **trois règles centrales ne sont pas identifiées**, et la
recherche antérieure y a passé des semaines. Ce qui a été fait aujourd'hui :
l'**infrastructure** (pilotage headless de tout Mode, extracteur, datasets
frais) + une **validation partielle** d'une règle. C'est le préalable à la
recherche, pas son achèvement.

**Prochaine étape concrète** (ordre de valeur) : (1) Hoggy sur le dataset frais,
en ciblant des cas qui départagent les hypothèses de pivot ; (2) le décalage
pose↔fill d'UBS pour refermer les 13 % d'échecs ; (3) la priorité d'admission de
marge sur des cas à requêtes simultanées.

## Artefacts créés

- `research/ea_analysis/beaver/gt_extract.py`, `tests/test_beaver_gt_extract.py`
- `research/ea_analysis/tester_gb_m37.ini`, `tester_gb_m35.ini`
- `research/ea_analysis/beaver/data/gb_m37_2026/`, `gb_m35_2026/`
- `docs/superpowers/specs/2026-12-08-gold-beaver-combo-design.md` (conception)
- `docs/superpowers/plans/2026-12-08-gold-beaver-combo.md` (plan)
