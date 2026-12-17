# Jev Forex hors ligne — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Vérifier si une calibration exclusivement Forex et des historiques plus complets changent les signaux de Jev.

**Architecture:** Analyse ponctuelle locale des décisions sauvegardées. Lire la base en mode `ro`, conserver les réparations dans une copie sous `data/`, utiliser les fonctions de calibration et de décision existantes sans lancer d'exécuteur.

**Tech Stack:** Python, SQLite, MT5 démo en lecture seule.

**Spec:** `data/jev-fx-20261216-163559.md` et demande validée : isoler le Forex, réparer puis rejouer hors ligne.

## Global Constraints

- 17 paires Jev 1.14, M15 et M5 séparés ; conserver coûts, filtres, calendrier et état de position enregistrés.
- Aucun prix interpolé, aucune écriture dans la base active, aucun ordre. Historique déjà exploré ; pas de revendication de rentabilité.

## Review Focus

1. Compte ou instrument différent : refuser le chargement.
2. Barres absentes, ambiguës ou non closes : ne pas inventer leur contenu.
3. Séparer temps de l'observation et date réelle de disponibilité du résultat.
4. Garder les signaux non évaluables au dénominateur, distinguer strict/exploration.
5. Ne pas mélanger les cadences, les sondes et les décisions manuelles.

---

### 1. Échantillon et isolement (2 min)
- [x] Vérifier le compte démo et la sélection `decisions` contre l'univers actif.
- [x] Figer l'échantillon et vérifier les identifiants ; exclure les sondes et les analyses manuelles.

### 2. Couverture (4 min)
- [x] Récupérer les minutes MT5, comparer aux évaluations connues ; essayer les ticks sur les minutes manquantes pertinentes.
- [x] Relabelliser uniquement les chemins complets ; conserver séparément tout résultat partiel et les exclusions. Dater les récupérations au moment réel.

### 3. Test (4 min)
- [x] Reproduire les actions archivées avec `policy.decide`. Comparer à cadence de recalage commune les historiques global et Forex, puis examiner le dernier état réparé.
- [x] Par jour UTC, ajuster uniquement sur les résultats déjà enregistrés dont l'horizon est terminé, avec embargo supplémentaire ; comparer historique croissant et glissant. Pas de normalisation, de seuil futur ni de mélange aléatoire.
- [x] Contrôler les totaux, les poids, la dérive, les signaux et les R simulés par période. Vérifier manuellement les résultats atypiques et les lacunes restantes.

## Résultats — 16 décembre 2026 à 16:42:18 UTC

Copie locale : `data/jev-fx-20261216-1641/jev-forex.sqlite3`. La vue `calibration`
joint les évaluations récupérées aux 11 752 décisions automatiques Forex sans
écraser les résultats d'origine. Le dossier `data/` reste local. La vue ne
contient ni les autres actifs ni les sondes ; elle sert à la calibration, pas
au calcul des exécutions. Fichiers d'analyse : `recover.py`, `replay.py`,
`recovered.json`, `fx-fit.json`, `bars-*.json`, `walk_forward.json`,
`hypothetical-repaired-bars.json`, `scores.json`, `sensitivity*.json`.

### Données et limites

9 680 évaluations de contrôle reproduites. 1 752 décisions arrivées à échéance
sans résultat utilisable, dont 1 627 traversent 21:59–22:04 UTC. Pour chaque
minute absente retenue, MT5 renvoie un intervalle encadré par des cotations,
sans tick dans la minute, et l'agrégat des M1 disponibles concorde avec M5.
Début et fin de l'horizon exigés, aucune interpolation ni décalage d'horizon.
Les sources MT5 ne garantissent pas l'exhaustivité en amont : ces cibles de
calibration sont une reconstruction, pas des prix d'exécution. Aucun R
ajouté aux cibles reconstruites ; les estimations de R restent séparées.

| Cadence | Cibles initiales | Récupérées | Cibles utilisables | Fenêtres sans chevauchement par paire, cumulées |
|---|---:|---:|---:|---:|
| M15 | 3 354 | 879 | 4 233 | 313 → 262 |
| M5 | 6 326 | 403 | 6 729 | 389 → 420 |

470 dossiers exclus (369 bornes absentes, 101 couvertures incertaines) et
320 horizons non échus. En M15 l'horizon moyen sélectionné passe de 311 à
449 minutes : la sélection chronologique retient des fenêtres longues qui
en remplacent plusieurs courtes. Après récupération, 0/17 paire validée
à chaque cadence. Le score de dérive `big_move` reste au-dessus de 1,5 :
5,7849 en M15 et 5,5359 en M5. Les deux prévisions de sortie sont également
en alarme. Les paramètres et le compte démo actifs n'ont pas été modifiés.

### Tests et interprétation

Prévisions sauvegardées et filtres actuels ; pas de nouvel appel au modèle.
Les coûts sont les estimations archivées. Sur toute la période, le contrôle
des EV est exact ; 4 actions sur 11 752 diffèrent avec les règles actuelles,
toutes le 11 décembre. Sur les dernières 72 h, concordance des 3 673 actions
et listes de filtres. Ni les signaux simultanés ni les positions historiques
ne constituent une simulation de portefeuille.

- Du 8 au 16 décembre, 3 711 décisions M15 et 4 777 M5. Recalage par barre
  avant la décision avec les seules observations enregistrées à temps, purge
  de l'horizon et embargo de 10 % arrondi à la minute supérieure. En M15,
  le périmètre global donne 21 signaux, le Forex 45, tous exploratoires et
  concentrés le 8 pour le Forex. Sur 41 résultats Forex complets : −0,0993 R
  en moyenne ; en incluant 4 évaluations reconstruites : −0,1238 R. En M5,
  2 signaux Forex, un seul évaluable. Aucune conclusion de rentabilité.
- Sensibilité au recalage : à minuit UTC, la fenêtre croissante Forex donne
  47 signaux M15 et aucun en M5 ; sur sept jours glissants, aucun. Le contrôle
  global quotidien génère 107 signaux M15, dont 90 le 14 : il garde le poids
  de `big_move` jusqu'au lendemain malgré l'alarme intrajournalière. Ce n'est
  donc pas une reproduction du fonctionnement en direct.
- Sur 72 h : 7 signaux M15 archivés, zéro avec isolation Forex seule. Dans
  le scénario rétrospectif avec historique réparé et recalage par barre,
  7 signaux aux mêmes identifiants et sens qu'à l'origine, zéro strict, aucun
  signal supplémentaire. Zéro en M5. Scénario hypothétique : les données
  récupérées aujourd'hui sont supposées disponibles dix minutes après la
  fin de leur horizon, plus embargo. Cette hypothèse ne s'applique jamais
  au test principal ; les dates de récupération réelles restent dans la copie.
- Une calibration gelée avant les 72 h avec historique reconstruit donnerait
  285 signaux M15 exploratoires, car elle manquerait la réactivation de
  l'alarme du 14 à 09:15 UTC. Sur 225 évaluables : −0,0435 R ; sur 78 évaluables
  sans chevauchement par paire : −0,0629 R. Ce test de sensibilité ne justifie
  pas de figer les poids ni de retirer la protection.

Contrôles : intégrité SQLite, rapprochement des signaux par identifiant et
sens, bornes temporelles des entraînements, reproduction des deux calibrations
depuis la vue isolée. Aucun test prospectif post-récupération à cette date.
