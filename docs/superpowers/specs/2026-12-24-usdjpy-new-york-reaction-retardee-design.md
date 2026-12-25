# USD/JPY New York : réaction déjà faite ou retard du yen

Le [test refuge US500](../../recherche/2026-12-24-usdjpy-new-york-us500-refuge.md)
n'a pas tenu la surcharge. L'expérience reprend uniquement ses signaux
de vente. Elle teste si l'état d'USD/JPY avant l'entrée change la suite,
sans supposer que le yen est toujours une valeur refuge.

## Avant lecture des résultats

- Même baisse `US500.pro` ≥ **0,30 %** de 09:30 à 10:00 New York, même
  décision à 10:00:01–05. Même contenu et mêmes empreintes des fichiers
  que le test refuge ; le calendrier et les conversions DST sont inchangés.
- Lire les deux mêmes M15 **USD/JPY clôturées** avant 10 h. Classer le
  signal **déjà réagi** si `USDJPY_close_10h < USDJPY_open_9h30`, et
  **retard** sinon. Si une barre manque ou n'est pas valide : non classé,
  pas d'entrée. Le seuil est zéro, pas optimisé ; le prix après 10 h ne
  décide pas du groupe.
- Deux passes du même banc MT5, chacune vendant USD/JPY sur un groupe
  seulement. Même stop 20 pips, pas de TP, sortie après une heure (si
  encore ouverte), risque nominal 0,50 % et capital initial fictif
  10 000 USD. Aucune annonce. Fenêtre **01/01/2023–23/12/2026 exclu**,
  dernier tick attendu le 22/12/2026. Ne pas additionner deux courbes
  d'équité natives.
- Publier séparément le nombre de trades net, PF, DD, stress de 1,7 pip,
  les deux blocs et le résultat hors meilleur jour. Consigner le nombre
  de jours non classés. Comparer les jours et cotations au témoin test
  refuge, et vérifier que les deux groupes sont disjoints et couvrent
  tous les signaux classables. Les règles ne sont pas modifiées après
  résultat ; ni remplacement de la v0.1 Tokyo, ni combinaison Tokyo + NY.

Critère minimal pour une nouvelle étude : au moins 100 trades et 30
par bloc, PF > 1,30 et net stressé positif dans chaque bloc, DD d'équité
< 10 %, pas de dépendance au meilleur jour. Fenêtre déjà vue : si elle
échoue, constater l'échec plutôt que de rechercher un seuil favorable.
Le démo, les **2 % partagés** et le relevé armé restent inchangés.
