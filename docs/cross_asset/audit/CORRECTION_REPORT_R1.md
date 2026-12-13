# XASSET — exécution du plan de correction R1

**Décision : NO GO prédictif. La version R1 est techniquement renforcée, mais le test statistique préenregistré n'est pas passé.** Le scellement de nouveaux holdouts de marché MT5 et l'acceptation de publications non vides pour ce marché sont bloqués par la politique. Les fixtures et la recherche exploratoire restent disponibles. Le **5,55/10** publié précédemment n'est pas remplacé par une note auto-attribuée.

## 0–1. Référence et qualification statistique

- [Baseline](CORRECTION_BASELINE_R1.json) : commit `c59019c7c68f6b1b179468da70c3cb0eadebcbb7` et 38 empreintes de fichiers locaux non indexés ; 13 archives vérifiées inchangées. Avant correction : 1 255 tests Python réussis, 2 ignorés, 99 tests frontend, build et Chromium passants. [Empreintes finales](CORRECTION_FINAL_SHA256_R1.txt).
- Le [protocole R1](CORRECTION_INFERENCE_SPEC_R1.md) fixe les seuils avant exposition à l'évaluation, puis compare deux politiques sur les **mêmes** réplications. Le cas d'effet concentré dans deux quarts peut passer l'ancien filtre par moitié et est rejeté par le nouveau. Une cohorte avec attrition non bornée reste `INSUFFICIENT_EVIDENCE` même si la MSE mesurée est favorable.
- [Évaluation R1](CORRECTION_STRESS_R1_EVALUATION.json) : **9 familles × 1 000 réplications synthétiques**, graine fixée. Un premier lancement a été arrêté au budget de 600 s, sans résultat partiel retenu. Le recalcul accéléré agrège les mêmes tirages en poids NumPy ; il a comparé sorties numériques et verdicts avec la boucle de production avant l'évaluation. Aucun changement de graine, seuil ou taille après observation. Les plages où un nouveau correctif ne fait que distinguer absence de support et rejet scientifique n'ont pas été comptées comme des validations.

| Cas | Ancien validateur v4 | Candidat v5 | Critère / interprétation |
|---|---:|---:|---|
| Nul iid | 25/1 000 faux verdicts | 7/1 000 | Borne supérieure v5 ≈ 1,65 %, sous 7,5 %. |
| Nul persistant | 120/1 000 faux verdicts | **62/1 000** | Borne simultanée supérieure v5 **8,32 %**, supérieure à 7,5 %. |
| Effet utile de 5 % | 142/1 000 repérés | **69/1 000** | Borne basse v5 ≈ 5,63 %, inférieure au niveau de puissance exigé de 80 %. |
| Effet modéré de 15 % | 866/1 000 repérés | **565/1 000** | La prudence accrue coûte aussi de la puissance dans cette cohorte. |

Le profil « séances manquantes » étudie la sensibilité du scorer à des lignes clairsemées ; **ce n'est pas** un test de production du blocage d'attrition. Les tailles calculées correspondent à **un candidat**, des prévisions fixes et la bande HAC de repli ; pas de prétention sur une recherche adaptative de famille complète ou sur MT5. La correction n'autorise pas une nouvelle recherche de seuil sur la graine d'évaluation. Prochain essai : dimensionner la cohorte pour l'effet utile, puis comparer un estimateur adapté à la dépendance réelle sur développement et une graine indépendante ; conserver toutes les sorties négatives.

## 2–6. Travaux locaux et dépendances externes

| Lot | Réalisé et contrôlé localement | Ce qui reste ouvert |
|---|---|---|
| 2 — sessions/qualité | Couverture distincte fermé/attendu/reçu à temps/tardif/manquant ; intersection des calendriers des inputs et mise en chauffe ; refus de sceller si les fenêtres non chevauchantes ne couvrent pas tous les quarts. Absence de support = `INSUFFICIENT_EVIDENCE`. Tests DST, fermeture/absence, révision non rétroactive. L'UI ne qualifie pas la provenance sur la seule structure. | [Calendrier OANDA Europe partiel](BROKER_CALENDAR_R1.md), sans attestation du compte ni calendrier complet exact. Droits/vintages FRED inchangés. |
| 3 — séparation | Publication atomique bornée à un fichier de publication reconnu du même marché ; refuse un fichier sans rapport. Révocation signée sans lire le coffre et watermark persistant après redémarrage. [Runbook opérateur](../validator-operations.md). | Aucun compte, ACL, secret ou déploiement modifié. Deux identités distinctes restent à provisionner et tester ; le watermark seul ne résiste pas à une restauration arbitraire de toute la DB. |
| 4 — prospectif | L'intégration synthétique exerce sceau, maturité, signature et shadow ; le smoke réel **en lecture seule** reprend huit actifs mais n'émet aucun signal. | Aucun test de marché scellé ou rouvert. Attendre une politique qualifiée, calendrier, identités et candidat réel. |
| 5 — recherche | Vrai effet quadratique restitué sur fixture ; mêmes transformations des facteurs communs dans la référence, et comparaison aux sources linéaires. Déduplication persistante de la même période/données/règle/méthode avec graine statistique déterministe ; nouvelle photographie admise. Relevé réutilisé visible mais non compté deux fois dans la mémoire. | Recherche exploratoire, ni causalité, ni contagion qualifiée, ni couverture intégrale des filtres de marché. |
| 6 — A–F | Authentification de prévisions et outcomes avec clés Ed25519 épinglées distinctes par rôle ; refus de bras absent, signature modifiée et timestamp incohérent ; empreintes des enveloppes et clés incluses au rapport. | Horodatage externe attesté pas encore fourni, Kairos distinct absent et aucun A–F de marché. Pas d'enrichissement Jev. |

## 7. Régression, charge et revue

- [Recalcul des archives](CORRECTION_ARCHIVE_REPLAY_R1.json) : 48 expériences historiques et résultats de référence conservés. Aucune validation de marché n'est déduite d'un rejeu.
- [Charge locale](CORRECTION_LOAD_R1.json) : première exécution interrompue au timeout fixé. La trace de diagnostic montrait des calculs de panneaux SQLite/rendements identiques concurrents. Après mutualisation bornée par fenêtre et horloge as-of, **160 requêtes, huit clients, 16 actifs, zéro erreur** ; p95 globale **6,4 ms**, p95 du point le plus lent **687 ms**, RSS supplémentaire **22 MiB**. Profil local synthétique uniquement, sans ingestion simultanée, sans déploiement multi-utilisateur. Ne pas extrapoler ce cache aux pointes de clés distinctes.
- Non-régression finale : **1 275 Python réussis, 2 ignorés ; 100 frontend réussis**, build Next, ESLint et Chromium en fixture et sur archive réelle. Une première passe Python lancée pendant calculs/charge a échoué au `test_http_decision_to_protected_mt5_trade_close_and_label` : zéro position dans la fixture. Relancé seul puis dans la suite complète sans test de charge concurrent, le test simulé a passé sans aucune modification du test ou de l'exécuteur ; la cause précise de l'échec intermittent n'est pas démontrée.
- Revue indépendante : comparaison non linéaire symétrique, prévention d'écrasement, faisabilité par quart, déterminisme du cache et provenance des rapports ont été traités. Les deux blocages externes principaux — preuve de calendrier et identités réelles — n'ont pas été artificiellement fermés.

**Suite :** qualifier la taille et la puissance, confirmer calendriers et accès, puis ouvrir une nouvelle cohorte prospective si et seulement si ces conditions sont vérifiées. Ni le GO ni un chiffre de note supérieure ne résultent de tests verts seuls.

Le [retest de dimensionnement R2](CORRECTION_REPORT_R2.md) exécute cette première branche ; son résultat synthétique dépasse la capacité du protocole marché actuel et ne change pas le verdict R1.
