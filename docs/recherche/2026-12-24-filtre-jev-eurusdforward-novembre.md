# Filtre JEV 1.16 sur les entrées d'EURUSDForward — novembre 2026

Recherche du 24/12/2026, demande du propriétaire : « demander à JEV s'il valide
le trade ; si oui on entre, sinon on n'entre pas ». Test en **rejeu** (aucun
ordre réel), EURUSDForward, novembre 2026, ticks réels. Modèle imposé par le
propriétaire : **typesafe/jev-1.16** (confirmé par l'API sous le nom
`typesafe/jev-1.16-20261216`).

## Règle de validation (figée avant toute lecture des résultats)

> JEV valide un ordre rempli si P(target_first) > P(stop_first), lu sur le
> bracket du côté de l'ordre, avec les barrières et l'horizon exacts de l'ordre.

- **Candidats** : les ordres stop posés par l'EA dans la fenêtre ; les ordres non
  remplis (annulé OCO, expirés) sont hors champ — aucun P&L de toute façon.
- **Point de décision** : le remplissage (l'entrée réelle). Au posage, la
  grammaire des questions (barrières autour du prix courant) ne peut pas
  représenter un stop dont les niveaux sont au-dessus du marché.
- **Barrières** : distances SL/TP en % du `last_price` de l'état (le texte de la
  question les attache au prix courant) ; arrondi 3 décimales de pourcent
  (`0.085%` / `0.163%` pour le 09/11) — fidèle à ~0,1 point de base.
- **Horizon** : minutes (arrondi au supérieur) entre le fill et 22:45 heure du
  rapport (= 16:45 NY en EST, le plafond de sortie de l'EA ; décalage NY↔Paris
  de 6 h en novembre).
- **État envoyé** : état FX compact (instrument, as_of, last_price, blocs M15/M60,
  ATR, session, spread) + `trade_plan` (l'ordre candidat). Le `build_state`
  standard du harnais décrit un perp USDT (funding/flow/liquidations sans objet) ;
  un état FX compact documenté le remplace. **Aucune fréquence de base empruntée**
  (voir « v1 et v2 » plus bas).

## v1 et v2 : deux mesures, le même verdict

**v1 (état initial) contenait des défauts, trouvés par la relecture indépendante
et corrigés ensuite :**

1. **Fuite de données futures** : la première mesure envoyait dans l'état les
   fréquences observées de l'étude du 05/12 (TP 10,53 % / SL 28,07 % / ni 61,40 %).
   Ces 57 fenêtres incluent 18 issues POSTÉRIEURES aux décisions de novembre —
   v1 n'était pas un rejeu causal strict. L'ancre contredisait aussi le texte de
   la question (qui présente ses fréquences comme récentes et exactes).
2. **Spread faux** : les barres de novembre du testeur ont un spread de 0
   (artefact) ; v1 l'envoyait comme une mesure. Corrigé : 0 = inconnu.
3. **État modifié après la sonde** : la sonde validée du 09/11 n'avait ni les
   fréquences ni `trade_plan` ; l'appel final, 38 s plus tard, les avait. Le
   verdict n'a pas changé mais la modification n'était pas déclarée — elle l'est
   maintenant.

**v2 (correction pré-déclarée, la règle figée inchangée)** : état sans aucune
fréquence empruntée, spread inconnu, garde refusant une série périmée. Coût
supplémentaire ≈ 0,00016 $.

| Mesure | 09/11 (gagné +133,28) | 25/11 (gagné +152,35) | Filtré |
|---|---|---|---:|
| v1 (avec ancre empruntée) | P(TP) 0,10 / P(SL) 0,31 → REFUSE | P(TP) 0,10 / P(SL) 0,29 → REFUSE | 0,00 € |
| v2 (sans ancre) | P(TP) 0,20 / P(SL) 0,44 → REFUSE | P(TP) 0,13 / P(SL) 0,41 → REFUSE | 0,00 € |

Sans l'ancre, JEV est encore **plus** pessimiste : les refus ne viennent pas de
l'ancre. La sonde n°1 (09/11, état incomplet) donnait déjà 0,09/0,32 — trois
mesures concordantes sur le même sens.

## Candidats et verdicts

Novembre compte **6 candidats** (2 remplis, 1 annulé OCO, 3 expirés) ; les
**2 remplis** ont été soumis à JEV 1.16 (barrières = distances en % du last_price
de l'état) :

| Fill | Ordre | Barrières SL/TP | P(TP) | P(SL) | P(ni) | Verdict | Résultat réel |
|---|---|---|---:|---:|---:|---|---:|
| 09/11 17:12:32 | long, entrée 1,12019, SL 1,11908, TP 1,12186, 333 min | 0,085 % / 0,163 % | 0,10 (v1) / 0,20 (v2) | 0,31 / 0,44 | 0,59 / 0,36 | **REFUSE** (v1 et v2) | **+133,28 €** (TP touché) |
| 25/11 17:40:21 | long, entrée 1,09568, SL 1,09364, TP 1,09874, 305 min | 0,171 % / 0,295 % | 0,10 (v1) / 0,13 (v2) | 0,29 / 0,41 | 0,61 / 0,46 | **REFUSE** (v1 et v2) | **+152,35 €** (TP touché) |

*(Correction de la relecture : les barrières du 25/11 ont d'abord été affichées
en pips — 18,7 — au lieu des bp réellement envoyés, 17,1/29,5.)*

## Résultat

| | Trades | Net |
|---|---:|---:|
| Rejeu sans filtre | 2 | **+285,63 €** |
| Rejeu avec le filtre JEV (règle figée) | 0 | **0,00 €** |

Le filtre a refusé les deux trades du mois, tous les deux gagnants. Sur cet
échantillon, le filtre aurait **coûté** le gain du mois.

## Lecture honnête (à ne pas dépasser)

1. **Échantillon de 2 trades** : aucune conclusion statistique n'est possible, ni
   favorable ni défavorable au filtre.
2. **La règle figée est structurellement sévère** : avec des fréquences de base
   mesurées TP 10,5 % contre SL 28,1 % (étude du 05/12, barrières/horizons de
   cette étude), P(TP) > P(SL) n'est vrai que rarement — le filtre refuse par
   construction la grande majorité des candidats. Les refus de novembre sont
   cohérents avec cette structure, pas une surprise.
3. Les probabilités des deux candidats sont proches et pessimistes, avec ou
   sans ancre (P(TP) 0,10-0,20 contre P(SL) 0,29-0,44) : peu de discrimination
   entre situations — cohérent avec les conclusions de calibration de décembre
   (AUC direction ≈ 0,51).
4. Une autre règle (ratio TP/SL, seuil sur `big_move`, abstention conditionnelle)
   aurait d'autres comportements — **toute nouvelle règle doit être figée avant
   la lecture de nouvelles données** ; ce rapport n'en propose pas.

## Coût et reproductibilité

- Appels facturés : 5 archivés (2 décisions v1 + 2 décisions v2 + sonde n°2)
  ≈ **0,0005 $** au total sur un plafond de 0,50 $ ; clé OpenRouter du
  propriétaire, jamais affichée. **La sonde n°1 n'est plus archivée** (son
  fichier a été écrasé par la sonde n°2, même chemin) : ce que le rapport
  annonçait (« tout est archivé ») était inexact — corrigé ici.
- Tout est archivé : `answers.jsonl` (v1) et `answers-v2.jsonl` (v2) — état
  complet, questions, réponses, coût, verdict par décision —, `probe.json`
  (sonde n°2), le CSV des barres M1 exportées du lab (61 631 barres,
  01/10→30/11), le rapport testeur figé
  (`tests/fixtures/eurusdforward-nov2026-report.htm`), l'exporteur M1.
- La sonde n°1 (état périmé, historique M1 du lab arrêté au 30/10) est déclarée
  caduque ; les résultats ci-dessus viennent des appels à état correct.
- Outils : `scripts/jev_gate_test.py` (+13 tests : règle figée, état v2 sans
  ancre, garde d'antiquité, résumé qui ne compte jamais un sans-réponse comme
  un refus), driver de rejeu `scripts/replay-gbpusdforward-month.py`
  (paramétré EA/symbole/magic), drivers du workspace SDD (`task3_export.py`,
  `task3_probe.py`, `task4_run.py` avec contrôle du modèle par ligne, une
  relance réseau puis arrêt propre, et mode `--summary` recalculé des archives).
- Le registre du harnais reste 1.14/1.13 (contrat `tests/test_openrouter.py`
  inchangé) ; 1.16 est enregistré au runtime par le filtre uniquement.

## Avertissement pour toute réutilisation

Les défauts trouvés par la relecture sont corrigés dans le code (fuite d'ancre,
spread, état périmé, sans-réponse ≠ refus, contrôle du modèle, relances). Il
reste codé en dur pour **novembre 2026 uniquement** : le cap 22:45 heure du
rapport, le décalage CET = UTC+1 et l'horizon arrondi au supérieur — toute autre
période exige de les re-vérifier (le décalage NY/Paris change avec l'heure d'été).

## Périmètre et règles du chantier respectées

- Aucun ordre réel, aucun trade manuel : pure comptabilité sur rejeu.
- Sources SBG2 et MAIN intacts ; labs isolés (get_lab) ; préflight adapté.
- Le protocole forward JEV (débuté le 07/12) n'a pas été consulté ni modifié.
