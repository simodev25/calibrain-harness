# Plan d’amélioration — Scraper Oil (OILWTI.pro)

**But.** Améliorer le modèle Scraper Oil de façon **honnête** : corriger les défauts
réels, tester peu d’hypothèses **principielles**, et valider sur une fenêtre
distincte — **pas** ajuster des paramètres jusqu’à ce que le passé devienne
positif (ce serait du surapprentissage).

## Référence (baseline) mesurée

OILWTI.pro M15, Scraper Oil tel quel, mois par mois, 2024-01 → 2026-12 :

| Indicateur | Valeur |
|---|---|
| Net total (équivalent or) | **−2 963,95 $** |
| Fills | 845 |
| Mois positifs | 9 / 36 |
| Sortie dominante | `sl_trigger` (stops touchés) |

## Défauts identifiés (faits, pas hypothèses)

1. **Facteur d’échelle instable.** Il est calculé sur la volatilité de la fenêtre
   chargée, donc il change d’un run à l’autre (49 → 17 → 76 selon le mois). La
   même date testée sur deux fenêtres donne une **géométrie différente** →
   résultats non comparables. C’est un bug de reproductibilité.
2. **La géométrie or ne colle pas au pétrole** : la plupart des sorties sont des
   stops touchés, donc les entrées sont souvent prises à contre-sens du bruit.

## Hypothèses (principielles, pas de balayage)

| # | Hypothèse | Mécanisme | Coût |
|---|---|---|---|
| H1 | **Facteur d’échelle fixe** | rendre la géométrie reproductible | nul |
| H2 | **Stops plus larges** (multiplicateur global) | laisser respirer le bruit | 1 paramètre |
| H3 | **Moins de moteurs** (soustraction) | retirer les branches perdantes | 1 choix |
| H4 | **Filtre de tendance** (ne trader que dans le sens H4) | éviter le contre-tendance | 1 paramètre |

## Protocole (anti-fuite, anti-lookahead)

- **Ordre chronologique respecté**, aucun mélange.
- **Train : 2024-01 → 2025-12.** **Test (partiel) : 2026-01 → 2026-12.**
- **Purge/embargo** : les positions ouvertes à la frontière train/test sont
  laissées hors du train (horizon de sortie), pour ne pas contaminer.
- **Critère de succès fixé AVANT** : une variante n’est retenue que si elle est
  **positive sur le train ET sur le test**, avec un nombre de fills comparable.
  Une variante positive sur une seule fenêtre est rejetée (bruit).
- **Aucune** normalisation/statistique calculée sur tout l’historique.
- Je signale que j’ai déjà regardé 2026 : ce n’est donc pas une fenêtre
  parfaitement vierge, et je le traite comme **test partiel**, pas comme preuve.

## Étapes

1. Corriger H1 (facteur fixe dans `PARAMS`), vérifier la reproductibilité
   (même date, deux fenêtres → même facteur).
2. Mesurer H2 (multiplicateur de stop 1,0 / 1,5 / 2,0) sur le train.
3. Mesurer H3 (ABCD vs C seul vs A+C) sur le train.
4. Mesurer H4 (filtre de tendance H4) sur le train.
5. Retenir au plus une variante **train ET test positifs** ; sinon conclure
   honnêtement que le pétrole ne s’améliore pas par ces leviers.
6. Consigner résultats, limites et prochaine action.

## Résultats (exécutés)

**H1 — facteur fixe : corrigé.** Le facteur dépend maintenant **uniquement de la
chauffe** (point-in-time). Vérifié : `start=2025-01-01`, fin 2025-07 ou 2026-01 →
**facteur 69,92 dans les deux cas** (avant : il variait de 17 à 76). La géométrie
est désormais reproductible ; c’est un vrai gain, même s’il ne rend pas rentable.

**H2 / H3 — mesurés sur train (2024-02 → 2026-01) et test (2026).**

| Variante | Train net | fills | Test net | fills |
|---|--:|--:|--:|--:|
| ABCD, stop ×1,0 (référence) | −1 228 | 120 | −90 | 88 |
| ABCD, stop ×1,5 | −1 429 | 120 | −845 | 88 |
| ABCD, stop ×2,0 | −1 491 | 118 | −671 | 88 |
| C seul | +10 | 1 | 0 | 0 |
| A+C | −1 228 | 120 | −90 | 88 |

- **Stops plus larges (H2) : pire** sur train ET test.
- **Moins de moteurs (H3) : inutile** — « C seul » ne pose quasi rien (1 fill),
  « A+C » est identique à ABCD.
- **H4 (filtre de tendance) : non exécuté** — les leviers H2/H3 échouent déjà, et
  H4 demanderait de modifier le moteur ; je ne l’ai pas fait pour ne pas
  complexifier sans preuve.

## Conclusion

**Le clone Scraper Oil ne s’améliore pas par ces leviers.** Le résultat reste
**négatif sur le train ET le test** : ce n’est pas un problème de réglage, c’est
que **la logique de niveaux/pivots calibrée pour l’or ne s’applique pas au
pétrole**. Aucune variante testée n’est positive sur les deux fenêtres → rien
n’est retenu comme « amélioration » de performance.

**Ce qui est retenu** : uniquement le **correctif H1** (facteur stable et
point-in-time), qui rend les mesures reproductibles et comparables. C’est une
amélioration de **fiabilité**, pas de rentabilité.

**Prochaine action honnête (hors périmètre « régler le clone »)** : pour espérer
un edge sur le pétrole, il faudrait un **mécanisme différent** (pas un réglage) —
par ex. re-dériver la logique sur des runs natifs du pétrole dans le testeur,
comme on l’a fait pour l’or, ou tester une famille de signaux propre au pétrole
(régime, saisonnalité, stocks). À décider, pas à supposer.

