# Verdict : le vrai carnet ne suffit pas à expliquer les placements 3/10 en trop

**Question.** Les poses 3/10 surnuméraires viennent-elles simplement du mauvais état du carnet simulé ? Un seul test de séparation : garder les placements du simulateur de référence inchangés, puis vérifier si ces mêmes demandes auraient été empêchées par la marge ou l’occupation dans le carnet natif. Aucun nouvel essai de fenêtre ou de seuil. Aucun nouveau backtest MT5.

## Résultat

| Poses 3/10 du simulateur sans équivalent natif | 3–30 novembre | 1–4 décembre |
|---|---:|---:|
| Total, seconde + sens + prix + signature, avec multiplicité | **672** | **99** |
| Budget suffisant et aucun blocage par occupation selon les règles testées | **502 (74,7 %)** | **88 (88,9 %)** |
| Budget insuffisant même après retrait hypothétique compatible avec le simulateur | 1 | 0 |
| Occupation prouvée avec magic attribuable | 36 | 3 |
| Indéterminées : magic manquant ou dépendance à l’état de même seconde | 133 | 8 |

Parmi les 502 et 88 cas, **435 et 67** se situent à des secondes sans aucun changement de pending/position visible dans le journal natif. Aucun des 502/88 ne correspond à une demande 3/10 tarifée de même clé dans l’archive OHLC longue. En sens inverse, le journal accepte **63 poses en novembre et 19 en décembre** alors qu’un ordre du même sens et au même prix est déjà en attente : interdire les doublons indépendamment du magic ne résout pas le problème.

**Protocole et limites.** Le témoin instrumenté produit les mêmes résultats que `sweep_assembly`; les références natives ne servent qu’à classer les écarts. Les quatre catégories sont exclusives sur ces passages. Le budget d’ajout utilise la marge marquée bid/ask et la réservation maximale par sens. Un blocage de marge est retenu seulement s’il persiste sous les hypothèses favorables de remplacement. Une occupation certaine nécessite le magic de l’ordre ou de la position, connu par les exécutions du journal, et compatible avec les modules qui ont placé cette clé dans la simulation. Les cas dits sans blocage le sont avant et après chaque changement observable de la seconde, et passent le budget sans même enlever un ordre existant. Le contrôle sur les **222 poses natives de novembre et 56 de décembre** retrouve un budget suffisant juste avant leur ligne (tolérance 0,05 $). Cela ne démontre pas l’absence de tout contrôle interne caché et ne valide pas la décision de poser. Les archives peuvent omettre des intentions ; l’absence de demande tarifée ne prouve pas l’absence de signal.

## Décision et condition de reprise

**Geler le témoin.** L’occupation et la marge ne sont pas l’explication principale du surplus 3/10. Ne pas lancer une nouvelle série de filtres de marge, de fenêtres ou d’horaires sur ces mêmes écarts. Les bons scores obtenus en fournissant les vrais ordres restent des résultats conditionnels, distincts d’un clone autonome. La règle de première pose/recalage 3/10 reste non identifiée.

**Ne reprendre que sur un témoin qui fait une prédiction différente.** Le 5 novembre à **17:25** et **17:30** fournit un cas déjà documenté : même ticket en attente, même nouveau prix compatible, même marge de remplacement, mais action visible seulement à 17:30. Un nouvel artefact aurait de la valeur s’il permettait d’identifier, à ces deux instants, **le module, le prix évalué et le motif de décision** ; un simple rapport de trades ou de P&L ne suffit pas. Si les journaux ne peuvent pas fournir cette discrimination et qu’aucune hypothèse mécaniste n’en tire un nouveau témoin opposable, arrêter cette branche et livrer le modèle partiel avec ses limites plutôt que d’inventer le déclencheur.

Sources : [témoin et décomposition 3/10](AUDIT_PLACEMENTS_LOT1.md), [cas de recalage](AUDIT_RECALAGE_310.md), `margin_sweep_clock.journal`, `passage_source.read_period`, archive `long_OHLC` de `passage_twins`; cache M1 épinglé. Diagnostic Python en lecture seule côté MT5, aucune règle intégrée au simulateur.
