# Valeur prédictive et intégration XASSET — audit indépendant du 12 décembre 2026

**Décision : ne pas activer l’enrichissement.** Sur 1 599 décisions GOLD.pro, le contexte détériore le Brier à 5 min de 0,002041 par rapport à la cible seule (IC 95 % de la détérioration : −0,000310 à +0,004195). Il fait moins bien dans 4 semaines sur 5. Le gain contre la fréquence seule ne suffit pas : la cible seule fait mieux. Le moteur quantitatif du dépôt, réentraîné sur ces mêmes fenêtres, n’améliore pas non plus l’erreur quadratique observée. Ces résultats ne prouvent ni une dégradation universelle ni une absence d’effet.

**A–F prospectif : BLOQUÉ.** Les mesures ci-dessous sont un rejeu historique sur prix réels, pas des réponses Kairos/Jev ni une publication SHADOW. Les archives ne contiennent aucune cohorte prospective des six bras. Référentiel : `Calibrain-Cross-Asset-Intelligence-Master-Prompt.md:330–366,388–421` (§§16,18,19). Les références de code sont relatives à `calibrain-harness/` ; `model_*` désigne [independent_20261212](independent_20261212/).

## 1. Contrat et données

- **Sources publiques** : `data/xasset-evidence/2026-12-12/xasset-{llm,poc}-2026-12-12.xasset.sqlite3`, même marché et mêmes métadonnées par symbole. GOLD : 5 488 + 5 430 barres M5, 19/10 00:00–16/11 00:00 puis 16/11 00:00–11/12 22:00 UTC. Pas de doublon. `llm` est ici une source de **barres**. `m15-followup` : inventaire seul, aucune barre utilisée. Les trois bases contiennent 12, 16 et 20 expériences respectivement, zéro observation enregistrée, aucune table `shadow_predictions` ou `shadow_outcomes`. Ce sont des données de développement déjà explorées.
- **Lecture** : `mode=ro&immutable=1`, `query_only`, vérification préalable des journaux ; arrêt si réservation dans une des trois bases. Les deux M5 sont d’anciens schémas sans registre d’embargo ; celui de M15 est vide. Cela ne certifie pas l’absence de réservations externes. Aucun accès à un coffre, aucun test scellé. Source : `model_audit.py:34–79`, inventaire et empreintes des lignes lues `model_results.json:1–127` (par instrument : nombre, début, fin, nombre ingéré à +45 s).
- **Décision** : clôture M5 `t` connue à `t+5 s` selon `ctb/cross_asset/data.py:20–21,119–136,185–197`. Entrée de référence à `t+300 s`, sortie 5 min plus tard (principal), puis contrôle à 15 min **sur les mêmes barres M5**. Rendement log clôture/sur clôture, FLAT entre −2 et +2 pb inclus, DOWN dessous, UP dessus. Bande fixe de bruit, sans interprétation en coûts. Contrat choisi avant calcul ; aucun balayage de cibles, seuils, lags ou hyperparamètres. Pas de prix exécutable supposé.
- **Causalité limitée au temps de marché modélisé** : aucune des barres sélectionnées ingérée sous 45 s, zéro ligne avec `rows_for(observed=True, decision_delay=45)`. La disponibilité réelle historique ne peut donc pas servir de preuve prospective. Chemins contigus obligatoires, sans remplissage. Calcul indépendant des rendements, des labels et des entrées, contrôle ligne à ligne contre `quant.py:152–220` (`model_audit.py:82–120`).
- **Découpage** : 3 semaines initiales, puis 5 semaines glissantes à apprentissage croissant du 09/11 au 13/12 inclus, dernière observation le 11/12. Entraînement à chaque M5 admissible ; dernière disponibilité du label strictement antérieure à la borne du pli moins 13 barres (65 min). Test toutes les 20 min UTC, sans chevauchement des fenêtres cibles ; disponibilité du label avant fin de pli. Entraînement 5 min : 3 892 à 9 023 lignes ; tests 325/325/303/325/321. Les semaines 7–8 constituent une lecture tardive, avec réapprentissage hebdomadaire, **pas** un test final indépendant.
- **Couverture** : 1 708 clôtures GOLD observées sur la grille, 1 632 après historique cible, 1 623 avec contexte disponible (99,45 % des 1 632), 1 599 avec issue complète (93,62 % de la grille observée). Les 24 issues manquantes ne sont pas des abstentions. Aucune hypothèse de calendrier sur les créneaux sans clôture. Tous les modèles probabilistes et E sont évalués sur les mêmes décisions ; les deux empreintes concordent (`model_results.json:147–195,4693–4744,9050`).

## 2. Mesure probabiliste indépendante

Fréquences historiques lissées (+1 par classe) globales ou conditionnées au régime de volatilité de GOLD (moyenne des 12 derniers rendements absolus au-dessus ou non de la médiane train). Régressions logistiques multinomiales à pénalité L2 fixe 0,01, intercept libre, standardisation train seulement : simple = dernier rendement ; cible = simple + valeur absolue, volatilité ci-dessus et tranche UTC ; commun = cible + rendement EURUSD et valeur absolue (proxy USD imparfait) ; contexte = commun + mêmes variables SILVER et US500. Ces modèles d’audit ne sont aucun des bras de production. Voir `model_audit.py:95–165`.

Brier multiclasse sommé, BSS = 1 − Brier / Brier fréquence hors échantillon, log loss naturelle (plancher 10⁻⁶), RPS normalisé, ECE moyenne des trois classes à 10 tranches (`ctb/evaluation/metrics.py:24–40,61–74`, `model_audit.py:179–217`). Tous les vecteurs sont scorés. Pour la lecture directionnelle, signal si argmax DOWN ou UP ; FLAT vaut abstention directionnelle. Précision = bons signes / signaux, rappel = bons signes / issues non neutres ; couverture = signaux / lignes scorées.

| Horizon | Modèle | Brier ↓ | BSS % | Log loss ↓ | RPS ↓ | ECE ↓ | Préc. % | Rappel % | Couv. % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 min | Fréquence | 0,646081 | 0 | 1,06557 | 0,23977 | 0,0299 | 40,21 | 50,79 | 100 |
| | Régime | 0,642605 | +0,538 | 1,05869 | 0,23927 | 0,0162 | 40,21 | 50,79 | 100 |
| | Simple | 0,645810 | +0,042 | 1,06524 | 0,23963 | 0,0307 | 39,90 | 50,39 | 100 |
| | Cible seule | **0,640595** | **+0,849** | 1,05430 | 0,23908 | 0,0161 | 40,18 | 48,18 | 94,93 |
| | Commun | 0,640609 | +0,847 | 1,05464 | 0,23908 | 0,0215 | 39,91 | 47,79 | 94,81 |
| | Contexte | 0,642636 | +0,533 | 1,05788 | 0,23964 | 0,0275 | 38,83 | 46,13 | 94,06 |
| 15 min | Fréquence | 0,596939 | 0 | 0,97496 | 0,24655 | 0,0166 | 46,09 | 52,20 | 100 |
| | Régime | 0,595671 | +0,212 | 0,97093 | 0,24644 | 0,0127 | 46,09 | 52,20 | 100 |
| | Simple | 0,596760 | +0,030 | 0,97488 | 0,24644 | 0,0166 | 46,09 | 52,20 | 100 |
| | Cible seule | **0,595017** | **+0,322** | 0,96881 | 0,24624 | 0,0093 | 46,22 | 52,34 | 100 |
| | Commun | 0,595395 | +0,259 | 0,96913 | 0,24647 | 0,0091 | 46,22 | 52,34 | 100 |
| | Contexte | 0,595367 | +0,263 | 0,96919 | 0,24654 | 0,0143 | 45,28 | 51,27 | 100 |

**BSS du contexte contre la cible : −0,319 % à 5 min ; −0,059 % à 15 min.** À 5 min, 643 baisses, 333 neutres, 623 hausses ; le contexte prédit 1 214 baisses, 95 neutres et 290 hausses. Rappels respectifs 74,65 %, 7,51 %, 16,69 %. Exactitude ternaire 38,09 % contre 40,09 % cible. L’ECE UP vaut 0,0322 ; entre 30 et 40 % annoncés, moyenne 35,58 % contre 38,67 % réalisés (1 125 cas). À 15 min aucune prédiction FLAT au maximum, malgré 187 neutres ; rappel UP 7,85 %. Matrices, précision/rappel par classe, courbes de fiabilité et abstentions : `model_results.json:195–921,4744–5410`.

### Incertitude et stabilité

Gain = perte de référence **moins** perte du contexte, positif si utile. IC percentiles appariés par jour UTC, 4 999 tirages, graine 20261212, seulement 25 jours ; incertitude entre semaines et de réentraînement non modélisée. Effectif indicatif du contraste principal ≈ 1 375 (variance des écarts individuels / variance des moyennes bootstrap, plafonné à n), sans équivalence à 1 375 jours indépendants.

| Référence | Gain Brier 5 min [IC 95 %] | Gain Brier 15 min [IC 95 %] |
|---|---:|---:|
| Fréquence | +0,003445 [−0,002264 ; +0,009947] | +0,001572 [−0,001909 ; +0,005148] |
| Régime | −0,000030 [−0,004240 ; +0,004724] | +0,000304 [−0,002856 ; +0,003266] |
| Simple | +0,003174 [−0,002410 ; +0,009625] | +0,001393 [−0,001950 ; +0,004806] |
| Cible | −0,002041 [−0,004195 ; +0,000310] | −0,000350 [−0,002996 ; +0,001660] |
| Commun | −0,002027 [−0,003832 ; −0,000223] | +0,000028 [−0,002814 ; +0,002172] |

L’intervalle contre facteur commun est défavorable à 5 min, nominal et non simultané. Pour les 16 comparaisons agrégées de cet audit (5 Brier + 3 MSE, deux horizons), bootstrap recentré unilatéral de gain puis Benjamini–Yekutieli : aucun gain à 5 %, tous les q = 1. Calcul exploratoire, sans correction de la recherche antérieure du projet. Les sous-groupes restent descriptifs (`model_audit.py:168–177,259–268`, `model_results.json:922–1006,5411–5495,9053–9118`).

| Tranche UTC ou période | n | Gain vs cible 5 min | ECE contexte 5 min | Gain vs cible 15 min | ECE contexte 15 min |
|---|---:|---:|---:|---:|---:|
| 00–08 | 575 | −0,000477 | 0,0321 | +0,000584 | 0,0144 |
| 08–16 | 600 | −0,000142 | 0,0258 | −0,001950 | 0,0229 |
| 16–24 | 424 | −0,006849 | 0,0364 | +0,000647 | 0,0188 |
| Semaines 4–6 | 953 | −0,001744 | 0,0254 | −0,001300 | 0,0222 |
| Semaines 7–8 | 646 | −0,002478 | 0,0335 | +0,001050 | 0,0216 |

Les tranches sont horaires, pas des calendriers boursiers. À 5 min, gain négatif en volatilité basse (−0,002174 ; n=439 ; ECE 0,0410) et haute (−0,001990 ; n=1 160 ; ECE 0,0230). Le changement de signe tardif à 15 min ne se retrouve pas à 5 min. Voir `model_results.json:1007–4692,5496–9049`. Une cible, un fournisseur, huit semaines : aucune extrapolation à d’autres classes, stress ou fournisseurs ; aucune mesure de rentabilité, frais, glissement ou latence réelle.

## 3. E : calcul quantitatif effectivement exécuté

`ctb/cross_asset/quant.py:32–60,79–100,152–220,284–353` : `features`, `Rule` linéaire sans condition, `rows_for`, `_fit`, `_forecast`. Même contrat, mêmes lignes d’apprentissage et de test que ci-dessus, découpage d’audit (`model_audit.py:82–120,140–165`). E utilise les rendements signés courants, EURUSD comme contrôle, SILVER et US500 comme sources orthogonalisées. Il prédit un point continu. Aucune transformation artificielle en probabilités ; ni protocole natif `walk_forward`, ni artefact validé, ni émission en ligne.

| Moteur | MAE / RMSE 5 min (pb) | MAE / RMSE 15 min (pb) |
|---|---:|---:|
| Moyenne historique | 7,2912 / 10,3313 | 13,2843 / 19,4833 |
| Cible seule | 7,2945 / 10,3355 | 13,2863 / 19,4834 |
| Cible + commun | 7,2967 / 10,3345 | 13,2909 / 19,4889 |
| E complet | 7,3039 / 10,3364 | 13,2929 / 19,4914 |

Skill MSE de E contre commun −0,0363 % / −0,0259 %. Gains MSE (pb²) −0,0388 [−0,3856 ; +0,2874] / −0,0984 [−1,0805 ; +0,9225]. Signes corrects sans bande : 48,97 % / 50,41 %. `model_results.json:974–1006,5463–5495`. Aucun bras E probabiliste comparable à A–F.

## 4. Chemins effectifs et écarts prioritaires

| Bras | Ce qui existe et ce qui empêche la comparaison |
|---|---|
| A / B | Aucun Kairos distinct dans `ctb/models.py:44–59` ; `ctb/kairos/client.py:1–5` est le transport Jev. Aucun couple A/B archivé. |
| C | Jev 1.13/1.14 : `ctb/engine.py:677–719`, `ctb/kairos/questions.py:30,92,120–126`. Sept classes depuis `last_price`, pas trois depuis une entrée décalée. Aucune réponse alignée sur cette cohorte. |
| D | `ctb/features.py:316–353,371–397,424–435` fournit déjà régime, taux de base et, si disponibles, BTC, sentiment, SPX_fut, DXY, VIX. Aucun lien trouvé vers les relations XASSET validées dans la construction d’état. C ne veut donc pas dire « cible seule ». |
| E | Rejeu continu ci-dessus. `ctb/cross_asset/shadow.py:231–247` renvoie point, baseline, intervalle éventuel, probabilité calibrée nulle. Aucune publication marché observée. |
| F | Symétrisation et calibration existantes (`ctb/engine.py:693–719`, `ctb/policy.py:93–113`) sans ensemble A–F calibré incluant E. Ni prédictions, ni coûts, ni latences appariés disponibles. |

1. **P1 — qualification de marché bloquée, à préserver.** `ctb/cross_asset/validation.py:25–29,456–457,577–578` et `release.py:49–57` refusent le parcours MT5 réel de validation et de publication non vide. Le mode serveur est désactivé par défaut (`ctb/server.py:110–115,950–961`, `runtime.py:173–189`). Une fois configuré, SHADOW filtre les artefacts publiés, calendrier et fraîcheur, vérifie les conflits, l’embargo et la date d’insertion, puis règle les issues et suspend en cas de dérive (`runtime.py:266–313`, `shadow.py:95–229`). La sélection par cible compare les signes même pour des fenêtres différentes et conserve un seul représentant. Pas de contrôle explicite du mouvement déjà réalisé ni de filtre de régime dans `tick` ; `runtime.py:120–127,439` calcule le régime d’observation et affiche zéro actif. **Suite** : requalifier la puissance et la taille sur données futures, séparer les fenêtres, tester réaction déjà consommée, régime incompatible, séance fermée et suspension avant toute extension.
2. **P1 — le scoreur ne garantit pas la différence de traitement.** `ablation.py:52–107,141–150,160–205` vérifie identité déclarée, horodatages, vecteurs et intersection ; le mode signé ajoute la provenance déclarée, sans tiers horodateur. La sonde locale avec les six contextes explicitement désactivés et vecteurs identiques est scorée, une publication à l’entrée est refusée ; C/D seuls ne donnent aucun score (`model_audit.py:235–256`, `model_results.json:128–144`). Ce test de contrat n’est pas une performance. **Suite** : figer et attester l’état de base commun, le delta XASSET, les versions/conditions/validités, la calibration de E/F et le reçu avant entrée. Tester contextes absents, inversés ou dupliqués, réponses identiques avec véritables contextes différents, et dates falsifiées. Conserver les variables préexistantes identiques, dédupliquer leurs sources. Collecter abstentions, coût et latence par bras.
3. **P2 — disponibilité et couverture incomplètes.** `ablation.py:99–129,132–138,222–225` produit des comptes sur issues disponibles et des scores seulement sur l’intersection des six ; `--readiness` impose zéro et `BLOCKED` sans lire d’archive. La route `runtime.py:495–500,616` additionne seulement les 100 derniers groupes de `shadow.py:249–258`, donc peut manquer les seules issues anciennes. L’interface `web-next/components/XAsset.tsx:242,356–359` affiche état et motifs. **Suite** : compter sans pagination dans une requête dédiée ; distinguer non mesuré, absent et indisponible ; ajouter taux sur calendrier échu et sur issues disponibles, métriques par paire annoncées séparément. Tester 101 groupes avec seule issue dans le plus ancien, bras manquant, absence d’issue et zéro signal.

## 5. Reproduction locale

Depuis `calibrain-harness/`, avec les dépendances déjà présentes (versions et SHA dans `model_results.json`), sans service, appel de modèle, clé, ordre ou écriture produit :

```bash
PYTHONPATH="$TMPDIR/opencode/calibrain-audit-stats" .venv/bin/python -B docs/cross_asset/audit/independent_20261212/model_audit.py
CTB_ENV_FILE=/dev/null PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/cross_asset/test_ablation.py
CTB_ENV_FILE=/dev/null .venv/bin/python -B -m ctb.cross_asset.ablation --readiness
```

Le script régénère uniquement [model_results.json](independent_20261212/model_results.json). Deux exécutions ont donné les mêmes métriques agrégées et les mêmes décisions aux deux horizons. Cinq tests du scoreur réussis ; CLI `BLOCKED`. Les branches de signature ont été lues, sans manipulation de clés.
