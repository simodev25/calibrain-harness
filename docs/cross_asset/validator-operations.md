# Exploitation de la frontière de validation XASSET

**Runbook à qualifier.** Aucun compte, ACL, secret ou déploiement n'a été créé par ce document. Les tests locaux de signature, expirations et reprise ne prouvent pas la séparation OS. Le `NO GO` continue de s'appliquer en l'absence de cette preuve et des données prospectives.

## Répartition

| Objet | Validateur | Runtime |
|---|---|---|
| Clé privée Ed25519, coffre de validation, dossiers d'évaluation | Écriture/lecture dans un espace propre | Aucun droit d'accès |
| Répertoire de publication | Écriture et remplacement de la publication signée | Lecture seule, **pas d'écriture sur le répertoire** |
| Clé publique configurée | Fournie par voie approuvée | Lecture, clé épinglée sous contrôle du mainteneur |
| Journal de collecte et compteur d'acceptation | Lecture du snapshot autorisé ; réservation via workflow sous supervision | Écriture opérationnelle de collecte et du watermark ; aucun droit de signer |

Prendre les empreintes et permissions depuis chaque identité dans un environnement de qualification autorisé. Le test de refus doit cibler **des artefacts jetables dédiés**, jamais une clé ou un journal réels. Exiger qu'un runtime ne puisse ni lire les artefacts privés ni écrire/remplacer une publication ou le fichier de clé publique ; la séparation n'est pas acquise avant ce contrôle. Le watermark SQLite bloque le rollback à travers un redémarrage normal, **pas une restauration arbitraire du journal par sa propre identité**. Sécuriser sauvegardes et restauration ; contrôler le dernier horodatage/digest valide côté superviseur avant reprise. Prévoir un stockage non restaurable avec le journal pour résister aux opérateurs hostiles : ce besoin n'est pas clôturé.

## Publication, révocation et reprise

1. Vérifier le bon marché, le rapport et son horizon, le calendrier des prochaines séances et les résultats d'abstention. Le validateur publie via `python -m ctb.cross_asset.release ... --out <publication>`, qui prépare un fichier temporaire dans le même répertoire, puis remplace la publication. Ne jamais orienter `--out` vers le coffre, la clé ou le journal.
2. Révocation : `python -m ctb.cross_asset.release --revoke-all --key … --market … --out …/publication.json` peut signer un état vide sans ouvrir le coffre. Utiliser une heure `issued_at` strictement supérieure (attendre le changement de seconde si la dernière publication vient d'être émise) ; le runtime applique la révocation lors de sa lecture suivante. En cas d'incident clé, retirer l'autorisation d'émission dans la configuration de qualification, vérifier l'arrêt, puis remplacer la clé publique depuis un canal indépendant. Ne pas écraser une ancienne preuve pour révoquer : garder un journal d'événements supervisé.
3. Redémarrage ordinaire : le runtime collecte et lit à nouveau les valeurs signées ; il ne forge pas de publication. Vérifier que la phase `CALENDAR_UNAVAILABLE`/`EVIDENCE_UNAVAILABLE` n'émet pas. Les prévisions antérieures sont dédupliquées ; les maturités manquantes restent visibles. Une cohorte déjà testée n'est pas réouverte.
4. Si publication ancienne, illisible, expirée ou calendrier non confirmé : **abstention**, diagnostic dans l'overview, ouvrir le ticket avec empreintes non sensibles, sans texte de secrets. Ne pas prolonger la durée pour masquer un arrêt. Les opérations d'exploitation restent sans lien avec les gardes et ordres de Jev.
