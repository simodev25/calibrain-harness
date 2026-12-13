# Comparaison avant/après et notation

| Dimension | Poids | Avant /10 | Après /10 | Justification vérifiable |
|---|---:|---:|---:|---|
| Couverture fonctionnelle | 10 % | 4 | 4,5 | Matrice ; correction live/observations, mais contagion, bien des variables macro et méthodes avancées absentes. |
| Architecture et intégration | 10 % | 7 | 7 | Exécution intégrée, séparation de modules, backlog contrat provider et stockage/permissions. |
| Qualité des données | 10 % | 4,5 | 5 | Alias et réponses invalides rectifiés ; 8 instruments et un flux D1, sessions/roll et autres feeds non qualifiés. |
| Validité scientifique | 20 % | 3 | 5,5 | Fuite PIT et artefact ridge corrigés, reproduction 48/48 ; aucun contrôle de causalité, décalages et sources de biais persistants. |
| Autonomie réelle | 15 % | 4 | 4,5 | Deux nouvelles missions et échec non bloquant ; mémoire limitée et pas de boucle/agenda prospectif de revalidation. |
| Validation quantitative | 15 % | 3 | 5,5 | Nul persistant écarté après garde, preuve liée et analyse de sensibilité ; validité asymptotique non suffisante, aucun holdout de marché ni A–F. |
| Code et tests | 5 % | 7 | 7,5 | Tests adversariaux rouges/verts et Playwright, CI ne lance pas encore le smoke navigateur, package complet non exécuté. |
| Sécurité | 5 % | 6 | 6,5 | Lecture seule et opt-out éprouvés, pas d'isolation OS/famille ni RBAC. |
| Performance | 5 % | 5 | 5 | Mesurée en local, coût quadratique explicite, pas de preuve de capacité multi-utilisateur. |
| Dashboard et exploitation | 5 % | 6 | 7 | Échec partiel, startup, statut coffre/modèle et blocages A–F visibles ; filtres, graphe et tests incomplets. |
| **Total pondéré** | **100 %** | **4,40** | **5,55** | Somme des notes × poids ; jugement d'audit, non confiance prédictive. |

### Conclusions comparables

- **Même cohorte archivée** : 48/48 effectifs reproduits, max erreur numérique SciPy sur corrélations `4,44e-16`, max erreur modèle NumPy indépendant `2,22e-16` avant et après. Le correctif a effectivement changé certains skills (écart absolu max `0,00684`), sans changer le verdict développemental (48/48 rejets). Aucun essai silencieusement supprimé. Revoir [sortie avant](BASELINE_QUANT_EVIDENCE.json) et [sortie après](FINAL_QUANT_EVIDENCE.json).
- **Même scénario nul répliqué** : 6/24 variantes qualifiées sous la règle précédente ; 0/24 après, **toutes abstentions** par dépendance/échantillon. Ce n'est pas une démonstration d'un taux de fausse validation de zéro dans le monde réel.
- **Critères opérationnels** : H4 natif peut passer l'échéance shadow sur fixture, mais pas le budget scientifique H4 de 93 jours. Fuite PIT et faux gain affine ne se reproduisent plus sur les fixtures ; accès fournisseur invalide, tâche bloquante, cutoff d'outcome et mode indisponible sont testés. Après correction, pas d'ouverture d'un test final réel pour « gagner » la note.
