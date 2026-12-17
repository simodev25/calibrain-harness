# Jev Forex — protocole d’observation du signal directionnel

**Statut : banc et pilote sur données fictives, collecte non lancée.** Suite de
[`docs/jev-forex-direction-sorties.md`](../../jev-forex-direction-sorties.md).
Le prompt actuel contient déjà un ancrage historique. La variante doit
donc tester une vraie différence : estimer **l’écart** à la référence à
partir d’éléments observés, plutôt que réécrire la consigne d’ancrage.

## Comparaison prospective

- **A** : Jev 1.14, question `direction` actuelle ; **B** : même modèle,
  même contexte, une seule estimation signée de `p − p_base`. L’estimation
  est nulle si les observations ne justifient pas de s’écarter de la
  référence. **C** : `p_base` enregistré à la décision, aucun appel.
- A et B ont le même nombre de questions, le même routage et la même
  éventuelle symétrisation. Le score de Jev en production (questionnaire
  complet) reste secondaire : changer aussi le contexte de génération
  empêcherait d’attribuer l’effet au changement de cible.
- 17 paires Jev Forex isolées, M15, horizon exact de 240 minutes,
  événement de marché et gardes opérationnelles historiques satisfaites.
  Sélection déterministe, au plus une fenêtre non chevauchante par paire.
  Vérifier la démo avant toute lecture MT5 ; stockage privé séparé,
  aucun ordre, aucun changement de routes ou de protections.
- Première étape technique sur fixtures : mêmes décisions et dates pour
  A/B/C, sortie invalide, duplication, panne et réponse trop tardive.
  Aucun accès aux cibles, à la base active en écriture ou à l’exécuteur.
  Un pilote facturé séparé ne sert qu’à vérifier le format et la latence,
  jamais à établir une performance.
- Avant tout appel prospectif, sceller le texte A/B, la date de départ,
  le plafond de requêtes et la fenêtre (20 jours de cotation après le
  départ, sans ouverture intermédiaire des résultats). Pas de mise en
  production. Une variante ou un seuil modifié ouvre une étude séparée.

## Critères de décision

1. **Prévision :** différence appariée de score de Brier contre A et C ;
   mesurer la part de réponses valides et les écarts de sens. Les échecs
   restent au dénominateur, sans prétendre qu’il s’agit de prévisions.
2. **Économie :** stop et cible actuels identiques dans les trois bras.
   Diagnostic du sens à `p > 0,5` (égalité ou réponse inutilisable :
   abstention, 0 R par opportunité). Ce diagnostic ne contourne pas la
   politique d’entrée réelle. Si possible, prix bid/ask horodatés et
   frais du courtier, puis stress de +1 pb. Statistiques par blocs de
   jours communs aux 17 paires ; publier résultat net absolu et différence
   contre A et C. Les chemins non prouvés restent non évaluables.
3. **Sélection :** avancer uniquement si le gain net absolu et les deux
   écarts appariés restent positifs à la borne basse à 95 %, avec
   correction des deux comparaisons, en incluant le stress de coût.
   Fenêtre ou couverture insuffisante : résultat non concluant, pas de
   prolongation décidée après lecture des performances.

Le diagnostic local de quatre jours sert à écarter les variantes
immédiates de sortie, pas à estimer la rentabilité d’une nouvelle consigne.

## Banc hors ligne

`research/jev_residual_shadow.py` sélectionne des instantanés synthétiques et
écrit A/B/C dans un SQLite propre à l’essai. Après l’arrêt d’un écrivain, la
reprise marque ses réponses en attente comme interrompues : elle ne rejoue
pas l’appel. `research/jev_residual_evaluation.py` rapproche ensuite les
opportunités et des résultats fictifs ; `advance` signifie seulement que
ce jeu de données satisfait la grille de décision.

Le banc utilise des temps UTC et attend la maturité de la dernière
fenêtre. Une échéance de réponse fixée à l’avance peut dépasser la
clôture, pas l’horizon de sa décision. L’évaluation vérifie la couverture
globale des réponses et la couverture appariée sur les chemins prouvés ;
un seul jour évaluable ne permet pas de produire une borne de confiance.
Le prototype additionnait un delta fictif ; le banc actuel décode une
réponse `choice` avec la règle `choice-margin-v1` avant de scorer la
probabilité. Une égalité à 0,5 reste une abstention, sans écrêtage des
réponses hors domaine.

```bash
.venv/bin/python -m pytest -q tests/test_jev_residual_shadow.py tests/test_jev_residual_evaluation.py
```

## Vérification du format fournisseur — 17 décembre 2026

Le scalaire signé du prototype était **un contrat fictif**, pas un champ de
l’API Jev. Sur la route [System One d’OpenRouter](https://openrouter.ai/docs/guides/community/typesafe-sdk),
[`noul`](https://docs.typesafe.ai/primitives/noul) est une probabilité de
« oui » dans `[0,1]`, et [`score`](https://docs.typesafe.ai/primitives/score)
une moyenne d’indices de niveaux entre `0` et `N−1`. OpenRouter classe
[Jev parmi les modèles de jugement, pas d’extraction](https://openrouter.ai/blog/announcements/decisions-api-v1) :
`extract_estimate` ne fournit donc pas de raccourci documenté pour ce modèle.
Vérification documentaire uniquement, aucun appel d’inférence.

Avant collecte, le bras B doit être reformulé et validé séparément.
Le calendrier, les seuils du manifeste et la couverture réelle du bid/ask
restent aussi à établir. Rien de cela n’est requis pour rejouer les fixtures.

## Mini-pilote `choice` — 17 décembre 2026

Trois états `SYNTHFX`, sans cotation ni état de compte, ont été envoyés à
`typesafe/jev-1.14-20261014` via TypeSafe/OpenRouter, une question par
requête, sans retry ni fallback. Les trois réponses ont les trois
probabilités attendues et une somme de 1. Les choix étaient `revise_up`,
`keep_base`, puis `revise_down`. Latence client min/médiane/max :
142,0 / 142,4 / 350,4 ms. Coût facturé total : 0,000066738 USD.

Contrôle du journal : trois identifiants distincts, route et version
validées, cohérence des coûts et des latences. Journal local :
`data/jev-choice-format-20261217/journal.jsonl`. **Format vérifié,
performance non testée.** Ce pilote ne fixe ni la conversion en delta
ni sa calibration ; ses états sont exclus de toute cohorte prospective.

La [conversion `choice-margin-v1`](2026-12-17-jev-forex-choice-conversion.md)
a été figée puis intégrée au banc fictif après ce pilote, sans données
de marché neuves.
