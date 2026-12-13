# EUR/USD +15 min — apport des bougies M1 au sens (exploratoire)

**Résultat : ajouter les dernières bougies M1 ne démontre aucun gain de sens, et dégrade légèrement le score.** Sur le lot de jour, le modèle M15+M1 obtient un Brier directionnel de **0,26351**, contre **0,26063** pour M15 seul, **0,25000** pour la constante 0,5 et **0,25066** pour la fréquence horaire. Les trois écarts sont **négatifs** et aucune borne inférieure à 95 % n'est positive. Verdict : **non démontré**. Analyse **exploratoire** : les fenêtres recoupent celles du premier modèle.

## Résultat sur le lot de jour 07:00–15:45 UTC

Entraînement 31 août–11 octobre (6 semaines), test 12 octobre–6 décembre (8 semaines), mêmes coûts, filtre de mouvement et horizon que le [modèle initial](2026-12-06-forex-local-15m.md). Deux régressions logistiques `C=1` (standardisation sur l'entraînement) sur les **mêmes** cas achat/vente : M15 (7 entrées) et M15+M1 (+4 entrées de rendement/accélération/position/RMS des 16 minutes closes).

| Étape | Créneaux | Admissibles | Directionnels | Semaines |
|---|---:|---:|---:|---:|
| Entraînement | 1 080 | 938 (86,9 %) | 238 (112 achat / 126 vente) | 6 |
| Test (filtré) | 1 440 | 1 299 (90,2 %) | 140 (61 achat / 79 vente) | 8 |

Sur le test, le filtre de mouvement gelé retient 357 fenêtres ; parmi elles, 140 ont un côté net positif après coûts. Brier binaire de `P(achat | un côté couvre les coûts)` :

| Bras / témoin | Brier | Écart vs M15+M1 | IC 95 % (hebdo) |
|---|---:|---:|---|
| M15 seul | 0,26063 | −0,00288 | [−0,00589 ; +0,00086] |
| Constante 0,5 | 0,25000 | −0,01351 | [−0,04685 ; +0,02002] |
| Fréquence horaire | 0,25066 | −0,01284 | [−0,05094 ; +0,02583] |

Seuil exigé : gain ≥ 0,005 **et** borne inférieure > 0 face à chacun des trois témoins. Aucun n'est atteint. Les deux modèles sont même **moins bons que la constante 0,5** : sur ces fenêtres, les entrées M15 et M1 n'apportent pas de signal directionnel exploitable, et les 4 entrées M1 ajoutent surtout du bruit.

## Pourquoi le lot de jour, et pourquoi « exploratoire »

Le créneau du soir réservé au départ (16:15–20:45) puis un créneau de nuit (00:00–06:45), tous deux **non chevauchants**, ont été écartés avant tout entraînement : hors journée, EUR/USD à +15 min dépasse rarement les coûts fixés.

| Créneau UTC | Couverture | Directionnels | Taux |
|---|---:|---:|---:|
| Soir 16:15–20:45 | 57,5 % | 38 | 11,6 % |
| Nuit 00:00–06:45 | 61,2 % | 53 | 10,3 % |
| **Jour 07:00–15:45** | **86,9 %** | **238** | **25,4 %** |

Même à couverture pleine, le soir plafonnerait à ~66 directions et la nuit à ~87, sous le seuil de 100. Seule la plage de journée suffit — mais elle **coïncide avec les fenêtres déjà examinées** par le premier modèle (07:00–15:45, test 12 oct–7 déc). Le test n'est donc pas un lot neuf : les écarts sont **descriptifs et étiquetés exploratoires**, pas une confirmation.

## Protocole

- **Données :** `EURUSD.pro` OANDA TMS démo, lecture seule, Last M1/M15 et Bid/Ask natifs. Convention inchangée : première mise à jour Bid/Ask entre +500 et +2500 ms sur chaque frontière, Ask→Bid pour l'achat, Bid→Ask pour la vente, glissement adverse 2 bp par exécution. `aucun` n'est pas une donnée inconnue.
- **Causalité :** aucune minute postérieure à `t`, pas de comblement, pas d'imputation. 16 clôtures M1 contiguës dont les extrémités coïncident avec M15 au demi-point courtier près ; tout trou supprime la fenêtre des **deux** bras. Séparation chronologique imposée par `exit_at` ; blocs UTC hebdomadaires.
- **Filtre et gel :** filtre de mouvement existant réutilisé sans réentraînement, `P(achat)+P(vente) ≥ 0,2881380491737048`, indépendant des labels. Code, modèles, filtre, références horaires et empreintes (train, modèles, modèle de mouvement) gelés **avant** l'import du test ; le lot de test porte l'empreinte du gel. Bootstrap apparié hebdomadaire, 5 000, graine 23 ; aucune grille.

## Limites

- Lot **exploratoire** (recoupement avec le premier modèle) ; ne pas présenter comme une confirmation sur données neuves.
- La conclusion vaut pour ce créneau, cet horizon (+15 min), ces coûts et ces entrées. Un autre créneau ou horizon n'est pas testé.
- Le filtre de mouvement a été établi sur la validation du premier modèle ; il est réutilisé tel quel, sans réentraînement.

**Aucun backtest d'exécution, aucun ordre, aucun appel Jev, aucun changement de filtre, d'horizon ou d'Auto-trade.** Audit indépendant reproduisant fenêtres, labels, filtre, probabilités archivées et écarts ; **786 tests Python réussis**. Même compte OANDA TMS démo, Jev 1.14 et Auto-trade activé constatés avant et après lecture.

[Protocole](../superpowers/specs/2026-12-06-forex-local-m1-direction-design.md) · [Décomptes](../../data/analyses/2026-12-06-forex-local-m1-direction/coverage.json) · [Gel](../../data/analyses/2026-12-06-forex-local-m1-direction/frozen.json) · [Résultats](../../data/analyses/2026-12-06-forex-local-m1-direction/scores.json) · [Vérificateur](../../data/analyses/2026-12-06-forex-local-m1-direction/audit_m1.py) · [Décomptes du soir](../../data/analyses/2026-12-06-forex-local-m1-direction/evening/coverage.json) · [Décomptes de nuit](../../data/analyses/2026-12-06-forex-local-m1-direction/night/coverage.json).
