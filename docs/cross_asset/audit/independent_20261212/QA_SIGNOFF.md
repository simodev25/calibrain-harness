# Contrôle de livraison — audit indépendant XASSET

**Réviseur : session d'audit principale, 12 décembre 2026.** Mandant : opérateur Calibrain. Contrôle documentaire livrable ; ne vaut pas permission opérationnelle.

| Contrôle | Conclusion |
|---|---|
| Cadrage et portée | Le fichier Master Prompt exact est identifié par empreinte ; les rapports antérieurs ont été conservés. La matrice comprend les phases, outils, contrats, critères et statuts bloqués. |
| Sources et droits | Les extractions sont archivées par source, symboles exacts et UTC ; accès MT5 démo en lecture seule et Treasury public. Pas d'accès aux données réservées, de clé ajoutée ou de nouveau coût modèle. Tests synthétiques et stages neutres marqués dans les rapports. |
| Transformations et dénominateurs | Sommes, clés, OHLC, horloges, chevauchements non indépendants et disponibilité modélisée vs effective vérifiés. La perte et l’ECE des bras historiques s'appuient sur le même ensemble d'issues mûres ; aucune observation du holdout n'a été utilisée pour ajuster les seuils. |
| Validité et sensibilité | Comparaison numérique indépendante, dix cas dans les deux sens, nuls persistants, test de proxy commun, BY et IC de la comparaison GOLD. Limites de calibration prospective, identités et calendrier explicitement ouvertes. Aucun résultat négatif n'est écarté. |
| Rendu et traçabilité | Les liens et le registre ont été contrôlés avec `verify_audit.py`, qui recompose également la note, les scores appariés et les effectifs. Web Next et Chromium vérifiés dans copie isolée. L'échec de la première fixture est séparé de la vérification de produit. |
| Cross-check de sécurité | 42 tests ciblés MT5/permissions/propositions/publication réussis. Pas d'approbation pour isoler de nouvelles identités, toucher au coffre réel, ni déployer en production. |

**Validation des livrables : oui, avec réserves.** Qualification opérationnelle : **non**. Voir `qa.txt` pour les résultats de contrôles automatisés. Les deux tests ignorés de la suite générale requièrent des rapports Beaver externes ; ils ne sont pas comptés comme réussis. Les lectures actuelles ne remplacent pas les deux fenêtres de cotation programmées.
