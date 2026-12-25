# Portefeuille Forward + Tokyo Nikkei au budget partagé de 2 %

**Question :** ajouter Tokyo Nikkei v0.1 filtre dollar aux trois Forward
améliore-t-il le portefeuille sous le **même plafond total de 2 %** ?
Rejeu historique uniquement, aucun changement du démo.

## Approches

- **Retenue :** rejouer des courbes MT5 natives (solde, flottant, ticket,
  volume) de chaque robot sur un seul compte de 10 000 USD, avec le même
  calcul de parts que l'allocateur du démo. C'est la méthode déjà utilisée
  pour les rejeux à 2 %, et le seul moyen de faire partager un budget à
  quatre EA, car le Testeur MT5 n'en exécute qu'un par passe.
- Écartée : additionner les rapports MT5 séparés. Le plafond commun et le
  risque des positions ouvertes ne seraient pas respectés.
- Écartée : relancer les trois Forward sur toute l'année. L'historique
  tick de l'or avant novembre 2026 n'est plus disponible localement.

## Règle figée

- Période **24/12/2025 → 23/12/2026 exclu**, dernier tick le 22/12/2026.
- Allocateur du démo (`policy.py`) : parts **2 % / nombre de robots**,
  ajustement `min(10 % du plafond, 30 % de la part)`, revue chaque lundi
  00:00 serveur sur les **20 dernières clôtures** en R, baisse sous
  −0,10 R, hausse au-dessus de +0,10 R financée par les baisses.
  Trois robots : 0,667 % ± 0,20 point. Quatre robots : 0,50 % ± 0,15 point.
  Le plafond de 2 % compte le risque aux stops des positions ouvertes.
- Forward : historique de scores depuis le 13/09/2022 ; courbes MT5
  archivées jusqu'au 01/11/2026, puis passes natives novembre–décembre
  2026 avec les mêmes sources instrumentées et réglages, raccordées le
  dimanche 01/11/2026 si les trois robots sont sans position.
- Tokyo : passe native instrumentée de la v0.1 filtre dollar avec le
  preset publié ; elle doit reproduire les **62 trades** du rapport annuel.
  Part neutre tant que Tokyo n'a pas 20 clôtures.
- Scénarios sur les mêmes dates : **A** trois Forward dynamiques,
  **B** quatre robots dynamiques, **C** quatre robots à 0,50 % fixe.
  Stress : +0,10 R par trade pour tous, plus 1,7 pip pour Tokyo.

**Ajout du 24/12, avant lecture de ses résultats — règle 2 proportionnelle.**
Même score (moyenne en R des 20 dernières clôtures, revue le lundi) ;
poids `1 + 2 × score` borné entre 0,5 et 2, poids 1 sans score ; part
`2 % × poids / somme des poids`, plafonnée à 1 % par robot. Une seule
formule testée : **A2** (trois Forward) et **B2** (quatre robots), mêmes
coûts de stress et même diagnostic sans le meilleur trade de Tokyo.

## Décision

B est jugé meilleur que A seulement s'il gagne plus **sans** augmenter le
drawdown d'équité ni la pire journée, reste sous **10 %** de drawdown et
dépasse encore A sous stress. Sinon, Tokyo reste hors portefeuille.
Cette année a servi à choisir le filtre de Tokyo : un bon résultat montre
une compatibilité, pas une validation. Aucun ordre, aucune modification
du démo ou de ses **2 % partagés**.
