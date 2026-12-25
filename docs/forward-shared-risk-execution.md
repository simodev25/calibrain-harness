# Budget partagé des Forward : qualification et bascule

**État : activé sur le démo `OANDATMS-MT5:62644067`, profil `VigiePartage2`.**
Les trois EA ont confirmé le mode partagé et des permissions d'Auto-trading
valides avant le démarrage du pont d'allocation. Aucun ordre manuel n'a été
envoyé et aucune exécution sur ce démo n'a encore été mesurée après la
bascule. `VigieDemo` reste le profil historique distinct. L'indicateur Vigie
est en lecture seule : son bandeau historique de simulation ne confirme ni
n'infirme l'état du garde. Il n'y a pas de validation FTMO.

## Ce que contrôle le garde

- Seulement les **nouvelles entrées** des trois Forward du compte OANDA
  `OANDATMS-MT5:62644067`, démo EUR en mode hedging, dans un seul terminal.
- Plafond de **2 % de l'équité pour l'ensemble**, plus une cible par robot.
  L'exposition des positions et des ordres en attente est retranchée du
  budget. Les deux stops EUR/USD ne sont pas considérés comme OCO : si les
  deux existent, les deux comptent. Tant qu'un ordre est visible, son volume
  initial reste réservé, même si le reliquat a baissé. Après disparition, le
  volume exécuté doit correspondre aux deals et à la position observée. Le
  lot est arrondi vers le bas ; le
  minimum du courtier n'est jamais forcé. Le plafond de lot de l'EA subsiste.
- Sans historique attesté, chaque cible est neutre : **environ 0,667 %**.
  Avec un historique qualifié, la politique utilise la revue hebdomadaire et
  les 20 clôtures valides par robot. Une suggestion de pause n'arrête pas un EA.
- Le budget réserve une estimation de perte en EUR, avec 20 points de marge
  sur le prix ; ce n'est pas une garantie de perte maximale. Les gaps,
  le glissement supérieur à la marge, les commissions et la variation de
  l'équité (ou du risque des positions déjà ouvertes) restent possibles.
- Le calcul Python publie `shared-stop-budget.tsv` séparément de `panel.tsv`.
  Au-delà de 90 s, en cas de séquence incompatible, de stop absent, de ticket
  disparu sans preuve ou de réservation incertaine, les **entrées** sont
  refusées. Les stops, objectifs, sorties horaires et annulations prévues ne
  dépendent pas du garde. Un fichier manquant ne rétablit jamais le mode à 1 %.
- Les EA utilisent le même journal local et verrou exclusif avant l'envoi.
  Un deuxième graphique du même robot et un second stop du même côté ne
  peuvent pas passer ce garde. Une lecture d'historique et un cours récents
  sont demandés, puis l'allocation est relue juste avant l'envoi.
  Le journal conserve les tickets observés ; une disparition ne suffit pas
  à libérer leur risque. Un envoi ambigu ne s'efface pas en redémarrant MT5.
  Un autre terminal, un EA non gardé ou un ordre manuel n'est pas coordonné.

## Vérification en laboratoire

```bash
python3 -B -m pytest -q -p no:cacheprovider tests
python3 -B scripts/verify-forward-shared-risk-native.py --temp-root "$MT5_LAB_ROOT"
```

Le script compile sans ouvrir de session de trading. Ne pas transférer les
fichiers d'identification du terminal d'exécution. Un laboratoire portable
authentifié séparément peut exécuter les deux bancs depuis le Testeur MT5 :

```bash
python3 -B scripts/run-forward-risk-tester-fixture.py --temp-root "$MT5_LAB_ROOT" \
  --build "$MT5_BUILD" --lab "$MT5_TESTER_LAB" --fixture journal
python3 -B scripts/run-forward-risk-tester-fixture.py --temp-root "$MT5_LAB_ROOT" \
  --build "$MT5_BUILD" --lab "$MT5_TESTER_LAB" --fixture orders
```

Le banc `journal` ne passe pas d'ordre. Sur le banc isolé OANDA M15 du 2 au
3 septembre 2024, il a émis `SBG_SELF_TEST_PASS` : verrou exclusif, absence
de remise à zéro sur réouverture et maintien d'une réservation incertaine.
Le banc `orders` utilise de vrais ticks historiques et **uniquement des
ordres simulés** dans le Testeur. Le 2 septembre 2024 sur EURUSD.pro M15,
il a compté les deux stops simultanés, libéré uniquement celui dont
l'annulation était confirmée, puis rapproché les deux remplissages d'une
  seconde paire. Il ne lance pas les trois EA de production.
Le banc `gate` exécute la garde elle-même dans le Testeur : il réserve les
deux stops EUR/USD, refuse la demande dupliquée, libère la première réservation
après annulation et garde le verrou logique après une réponse incertaine.
Le rejeu historique apparié à garde désactivé a donné les mêmes ordres et
deals que les anciens binaires (septembre 2024, 3 trades Gold, 1 EUR et 4 GBP
sur leurs fenêtres appariées). Les résultats du Testeur ne démontrent pas
la synchronisation du courtier en conditions réelles.

Dernier relevé : **2 217 tests réussis, 10 ignorés**, dont les cas de
remplissage partiel, de stop dupliqué et de recul de l'horloge sur le header
partagé. Les trois EA et le banc MT5 compilent
avec **0 erreur et 0 avertissement**. Ce sont des preuves de compilation et
de tests locaux, pas un résultat de backtest ni de validation sur le démo.

## Bascule et retour arrière

La version SBG2 utilise à la fois l'heure UTC et l'horodatage du dernier tick
du serveur. Une allocation ancienne ne peut donc pas redevenir utilisable par
un simple recul de l'horloge locale. Sur EUR/USD, chaque stop est limité à la
moitié de la part de l'EA ; aucun des deux ne peut prendre à lui seul toute
la part. Si un seul côté est armé, l'autre moitié peut rester inutilisée.

L'initialisation est strictement unique : le marqueur hors du dossier du
journal est écrit avant le journal, uniquement sur un relevé frais et plat.
Si le journal est absent alors que le marqueur existe, la création est refusée.
Ne jamais supprimer ces fichiers pour déverrouiller un résultat incertain ; un
arrêt pendant l'envoi peut laisser une réservation sans ticket.

1. Retenir un créneau hors des fenêtres d'entrée, vérifier compte/serveur,
   état hedging et EUR, un seul terminal d'exécution, zéro position et zéro
   ordre en attente. Archiver les trois binaires, les réglages et les journaux.
2. Initialiser le journal une seule fois depuis un état rapproché avec
   `forward-risk-budget.py --bridge-dir … --initialize-journal`. Ne pas
   publier d'allocation à ce stade. Garder intact le profil historique.
3. Charger le profil des trois EA gardés ensemble. Vérifier les trois lignes
   fraîches `SBG_MODE configured` sur le démo exact, l'absence d'EA historique
   et les permissions terminal et EA. **Publier l'allocation en dernier**
   et vérifier le suivi du journal. Un fichier présent ou une Vigie attachée
   ne constitue pas une preuve d'exécution. L'absence de permission
   Auto-trading bloque la réservation avant l'envoi ; un refus local certain
   sans ticket ne doit pas geler les autres EA.
4. En cas de `SBG_RECONCILIATION_REQUIRED`, conserver le journal ; rapprocher
   le résultat, les ordres, positions et deals auprès du courtier. En cas de
   doute, laisser les entrées à l'arrêt et conserver la gestion des sorties.
   Ni suppression du journal, ni relance, ni retour à 1 % ne résolvent une
   exécution inconnue.
5. Si un retour à l'historique est décidé, attendre un état rapproché, sans
   position ni ordre en attente, puis restaurer les trois réglages et binaires
   ensemble. Le rétablissement du risque historique de **1 % par robot** est
   une décision explicite ; ce n'est pas un mode de secours automatique.

## Relevé du 23 décembre 2026

- Bascule à plat vers `VigiePartage2`, PID MT5 `34781`, avec trois traces
  `SBG_MODE configured` pour les bons symboles, magics et permissions.
  Les binaires historiques et `VigieDemo` sont conservés.
- L'allocateur `34958` tourne en suivi. Son fichier frais `SBG2` vérifié
  totalise `1,999998 %` après arrondi par défaut, soit la limite neutre
  à l'intérieur du plafond de **2 %**. Les trois cibles sont `0,666666 %`.
- Le flux natif courant **n'atteste pas l'historique**. Le garde est actif,
  mais la modulation des parts ne peut pas commencer sur ce seul flux,
  même si le nombre observé passe à 20. Il faut une source attestée et **20
  clôtures valides par robot** pour un score. Ne pas forcer une répartition.
- Pont Vigie V2 `35426`, rattachement de la 1.03 sur `AUDUSD.pro` H1 vérifié.
  Le dernier relevé de bascule était à zéro position et zéro ordre en attente.
