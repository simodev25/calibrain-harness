# Pilote MT5 démo — reprises et critères de réception

- Interface du pilote : `http://127.0.0.1:8813/`. L'aperçu sur archives reste distinct sur `8812`. Calibrain normal reste sur `8800` / `8801` ; ne pas modifier son Auto-trade pour cette vérification.
- Lancer le module `ctb.cross_asset.demo_pilot` sur loopback avec `--workspace` pointant sur son répertoire privé, et `--ui-dir` pointant vers son export statique isolé. Le journal en place est lié à une seule identité démo. Ne pas passer `--campaign` pour un nouveau test de collecte sans budget explicite ; sur le journal courant, la campagne existante reste consultable et n'est pas relancée.
- Reprise du 12/12/2026 : le pont a répondu en démo et lecture seule, sans redémarrage MT5. Les paires du pilote sont `EURUSD.pro`, `GBPUSD.pro`, `USDJPY.pro`, en M5. La connexion a permis de récupérer des historiques ; aucune cotation fraîche n'a été observée le samedi. Le journal enregistre la première réception effective (`bars.ingested`) séparément de la disponibilité modélisée (`bars.available`). Un rattrapage n'est pas une bougie reçue à l'heure. La récupération incrémentale reconsulte un chevauchement de 24 bougies ; une omission plus ancienne demande une réconciliation explicite.
- Campagne de développement `e0e1e9b793334a13b9f2b128ebfbb087` : un appel à `deepseek/deepseek-v4.1-flash`, `PROPOSED`, coût retourné **0,00013937 USD**. Huit hypothèses testées, dont deux issues de propositions du modèle ; huit rejetées, aucune relation active. Cela démontre le fonctionnement de la chaîne de recherche, pas un gain prédictif.

## Réception sur deux séances ouvertes — à faire

1. Confirmer les heures d'ouverture du compte démo et les exceptions sur les fenêtres observées. Les [horaires publics](BROKER_CALENDAR_R3.md) sont utiles, mais ne constituent pas l'attestation du serveur. Ne pas provoquer une panne du terminal de trading pour les besoins du pilote.
2. Pour chaque fenêtre et chaque symbole exact : compter les barres attendues dans les plages confirmées, puis classer les fermetures, réceptions à l'heure (selon le seuil effectivement figé), réceptions tardives et absences. Lire `bars.end` et `bars.ingested` depuis une copie SQLite en lecture seule. Ne pas traiter une fenêtre non observée pendant l'arrêt du Mac comme une couverture confirmée.
3. Relever dans `pilot_feed_transitions` les passages de connexion, fraîcheur et indisponibilité ; confirmer le retour des cotations et l'absence de doublons après reprise du pilote. Les transitions de cotation ne suffisent pas à recalculer les heures de séance. Un éventuel compte non démo ou changement d'identité doit arrêter le collecteur du pilote, sans toucher aux autres processus.
4. Vérifier `/api/cross-asset/v1/predictions` → `{"items":[],"status":"NOT_QUALIFIED"}`, l'absence de boutons d'ordre et le refus des appels d'écriture sur `8813`. Aucune publication de signal ni activation shadow sans calendrier attesté, qualification indépendante et cohorte future conforme.

## Fenêtres d'observation fixées avant réception — 12/12/2026

| Date | Observation | Arrêt du décompte des réceptions | Repère provisoire |
|---|---|---|---|
| 14/12/2026 | 08:00–10:00 UTC (09:00–11:00 CET) | 12:15 UTC | 24 clôtures M5 par symbole |
| 15/12/2026 | 08:00–10:00 UTC (09:00–11:00 CET) | 12:15 UTC | 24 clôtures M5 par symbole |

Ce sont deux fenêtres de jour, pas deux séances complètes. Elles sont compatibles avec les horaires publics ordinaires, mais ne deviennent pas un calendrier attesté. Bout de fenêtre : `08:00 < clôture ≤ 10:00 UTC`. Réception à l'heure : `ingested - end ≤ 45 s` (seuil existant). Réception tardive : plus de 45 s mais avant ou à 12:15 UTC. Après cette échéance, une barre absente est « non enregistrée à l'échéance », pas « fermeture » ni « défaut du broker » ; un rattrapage ultérieur ne réécrit pas le résultat. Avant l'échéance, le statut est `PENDING`, pas un nombre de manquants.

Le relevé `demo_receipt_audit.py monitor` échantillonne uniquement l'état du pilote via HTTP GET sur loopback, sans proxy ni redirection, une fois par minute dans ces fenêtres. Il ne lance ni pont, ni campagne, ni moteur. Une minute sans relevé reste non observée ; un GET en échec est une tentative observée, pas la preuve d'une panne du courtier. Un pilote joignable sans sonde récente n'est pas compté comme un flux disponible. Le pointage minute ne mesure pas les pannes plus courtes ni l'état à partir de 10:00 ; pour la clôture incluse de 10:00, seule la réception en journal est utilisée.

Les fichiers restent hors du journal du pilote et portent son identifiant local. `report` recalcule un instantané provisoire en ouvrant SQLite avec `mode=ro` et `query_only`, sans requête d'écriture sur les données (SQLite peut gérer ses fichiers auxiliaires WAL/SHM). L'instantané automatique attend 30 s après 12:15 UTC pour laisser les écritures en cours se terminer ; le filtre fixe sur l'horodatage de réception reste 12:15 UTC inclus. Si un bilan échoue, l'autre fenêtre reste observée. Le Mac, MT5 et le pilote doivent rester en marche pendant les deux fenêtres ; ne pas changer les réglages d'alimentation sans demande.

Exécution locale en cours : processus observateur `73648`, pilote inchangé `67786`. Les JSONL et deux bilans `*-summary.json` sont attendus dans le répertoire privé OpenCode `calibrain-xasset-receipt.CccyQr`. Les deux bilans sont en attente au 12/12 ; un lancement sans collecte ne vaut pas une mesure.

### État initial vérifié (samedi 12/12, 13:49 UTC)

| Symbole | Bougies M5 déjà stockées | Reçues ≤ 45 s | Dernière clôture UTC |
|---|---:|---:|---|
| EURUSD.pro | 673 | 0 | 11/12 à 22:00 |
| GBPUSD.pro | 669 | 0 | 11/12 à 22:00 |
| USDJPY.pro | 673 | 0 | 11/12 à 22:00 |

Les **2 015** lignes sont issues du rattrapage du samedi, pas de sessions observées en temps réel. Le contrôle SQLite 3.51.3 ne trouve ni doublon de clé, ni valeur obligatoire manquante, ni orphelin, ni anomalie OHLC ou d'ordre des horodatages. Chemin de lecture : journal dédié, tables `bars` et `pilot_feed_transitions`, filtrées sur l'identité démo épinglée pour les barres. La qualité structurelle passe ; la fraîcheur est non testée en séance et la complétude n'est pas calculable contre un calendrier attesté. Aucun test de puissance R3 ni changement de qualification.

**Contrôle du bilan initial :** contrôle structurel générique sur la synthèse de trois lignes : 4 vérifications passées ; timestamps UTC vérifiés séparément (l'utilitaire générique ne compare pas les dates avec décalage). Bilan recevable pour décrire le rattrapage uniquement ; réception en séance et usage prédictif non approuvés.

### Vérification avant séance — 12/12/2026, 14:57 UTC

- Pilote `67786` et observateur `73648` confirmés actifs ; les PID de `8800`, `8801` et `8812` sont inchangés. L'observateur est lié au bon journal. Le bilan en lecture seule renvoie `PENDING` pour les deux dates, sans absence déclarée. Aucun deuxième observateur lancé.
- Le pont a revérifié le même compte démo épinglé, en lecture seule. Un échantillon du pilote a donné `CONNECTED_QUOTES_STALE` (0 cotation fraîche, 3 périmées). Ce relevé du samedi ne mesure ni la ponctualité en séance, ni une panne du broker. `predictions` renvoie toujours `NOT_QUALIFIED`, liste vide.
- Journal du pilote : **2 015** bougies M5, 673/669/673 sur EURUSD/GBPUSD/USDJPY, dernière clôture **11/12 22:00 UTC**. Lecture SQLite `mode=ro` et `query_only` : aucun doublon de clé, orphelin, champ obligatoire manquant ou incohérence OHLC/horodatage détecté. Aucun de ces rattrapages n'a été reçu sous 45 s.
- Les **35 tests ciblés** (`test_demo_receipt_audit.py`, `test_demo_pilot.py`, `test_session_data_quality.py`, `test_inference_qualification.py`) passent. La machine était sur secteur ; la veille automatique est configurée et l'observateur ne l'empêche pas à lui seul. Laisser Mac, MT5 et le pilote actifs pendant les deux fenêtres ; aucun réglage d'alimentation ou Auto-trade n'a été modifié.
- À **12:15:30 UTC** ou après, chaque jour, lire le `*-summary.json` puis comparer au JSONL correspondant. Vérifier 120 minutes effectivement échantillonnées, les réceptions `on_time`/`late`/`unrecorded_at_cutoff` et les éventuels trous de sonde. Les 24 clôtures par paire restent un repère provisoire tant que les [sessions du compte](BROKER_CALENDAR_R3.md) ne sont pas attestées.
