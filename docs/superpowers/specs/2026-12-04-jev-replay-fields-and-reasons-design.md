# Backtest — alignement des champs et motif lisible

Reprendre le style de **Period** pour **Symbol** et les champs de date. Remplacer la saisie libre du symbole par un select alimenté par les symboles exacts du catalogue, conserver les champs de date natifs pour leur clavier/calendrier et aligner ces contrôles sur la même ligne lorsqu’il y a la place. Même hauteur, bordures et variables du terminal ; retour à la ligne sur mobile sans débordement.

Dans **Decision at replay time**, distinguer l’action de la raison principale. Pour un `flat` causé par `historical economic calendar unavailable`, afficher « No trade — Historical calendar unavailable » et garder la date du curseur. Mettre les autres motifs et le texte archivé sous **Details**. Ne pas supprimer un motif non reconnu ; le laisser lisible. Présentation seule, aucun changement de la politique ni des anciens runs.

L’import d’un calendrier historique est un lot distinct. Il doit produire une couverture explicite avec une provenance et un horodatage antérieur ou égal à l’instant simulé ; une absence de données n’est pas assimilée à une absence d’événement.
