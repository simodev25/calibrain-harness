# Tableau de bord natif MT5 — lecture seule

## But validé

Afficher dans MT5 la santé des robots de l'observateur existant, sur un
graphique dédié. **Aucun bouton**, même d'actualisation ou de fermeture
dans le panneau : l'utilisateur le retire via la liste des indicateurs de
MT5. Actualisation automatique. Démo `OANDATMS-MT5:62644067` uniquement.
Aucun ordre envoyé, annulé, bloqué ou modifié ; aucun changement d'Auto-trading,
des EA, des graphiques voisins, de la liste de cotations ou du compte. Pas de
démarrage du terminal par Python, pas de DLL, pas de déploiement sur le terminal
principal pendant la qualification.

## Choix techniques et documentation consultée

L'[article 4503](https://www.mql5.com/en/articles/4503) explique la composition
d'une interface dans une classe, son rafraîchissement et la destruction de ses
ressources. `CAppDialog` crée par défaut les boutons Fermer et Réduire ; sa
bibliothèque installée a été vérifiée. Le choix retenu est donc une classe
`CPortfolioDashboard` qui possède un seul [CCanvas](https://www.mql5.com/en/docs/standardlibrary/canvasgraphics/ccanvas)
non sélectionnable. Elle reprend la composition de l'article sans hériter de
ses boutons et ne modifie pas les bibliothèques MT5. Un panneau web ne répond
pas à la demande ; un EA réservé à l'affichage occuperait inutilement la place
d'un EA sur le graphique. Un indicateur dédié suffit.

- [EventSetTimer](https://www.mql5.com/en/docs/eventfunctions/eventsettimer) :
  vérifier le rapport toutes les 2 s et collecter toutes les 30 s, même entre
  deux ticks ; mettre fin au timer et au canvas lors du retrait. Recalculer
  les dimensions sur changement de graphique, ne redessiner que si nécessaire.
- [HistorySelect](https://www.mql5.com/en/docs/trading/historyselect) et
  [TimeCurrent](https://www.mql5.com/en/docs/dateandtime/timecurrent) : le
  premier utilise l'heure serveur, le second donne le dernier tick connu,
  pas l'heure de collecte. Conserver ces notions distinctes. Python normalise
  les dates brutes via `BrokerClock` pour `Europe/Warsaw`, refuse les heures
  ambiguës/inexistantes, et réutilise la validation d'instantané existante.
- L'[AlgoBook](https://www.mql5.com/en/book/automation/experts/experts_ordercalcprofit)
  réserve `OrderCalcProfit` aux EA et scripts. L'indicateur exporte les faits,
  cotations et contrats ; Python estime le risque des contrats linéaires à
  partir des prix et conversions vérifiés, ou indique « inconnu ». Une
  conversion historique ne peut pas utiliser une cotation courante ou future.
- [FileOpen](https://www.mql5.com/en/docs/files/fileopen) et
  [FileMove](https://www.mql5.com/en/docs/files/filemove) : échange UTF-8 dans
  `MQL5/Files/PortfolioObserver/dashboard-v1/` du terminal concerné. Publication
  par fichier temporaire fermé puis remplacement, et lecture avec validation
  complète ; pas de `FILE_COMMON` partagé entre le terminal principal et les tests.

## Rendu : vigie compacte, française, sans interaction

En-tête graphite **VIGIE DES ROBOTS** avec état textuel **DÉMO · LECTURE SEULE**
et âge du dernier rapport. Trois cartes : **Budget théorique 2,00 % partagé**,
**Risque des positions**, **Risque des ordres en attente**. Les deux risques
observés restent séparés, sans total trompeur (les ordres peuvent s'annuler
mutuellement). Une barre de répartition par robot représente uniquement le
budget théorique, avec le reliquat inutilisé ; elle n'est pas une jauge de
risque réellement pris. Un tableau lisible présente robot, positions/ordres,
P&L net des clôtures observées, cible et état (p. ex. « Réduction suggérée »,
« Données insuffisantes »). Un bandeau discret présente les alertes calendrier.
Turquoise = données validées, ambre = incomplet/en attente, corail = source
invalide/périmée, avec des mots en plus de la couleur. Pas de fausse courbe ni
de donnée fictive affichée comme réelle. En fenêtre étroite, cartes compactes,
troncature mesurée du texte et indication des lignes masquées, pas de bouton.

Les mêmes robots restent configurés côté Python par couple `(magic, symbole)`.
Une quatrième ligne s'affiche sans retoucher l'indicateur. Le 1,50 % reste un
comparatif dans les rapports Python mais n'est pas affiché dans le panneau.

## Flux et états dégradés

1. L'indicateur `PortfolioDashboard.mq5` lit l'instance ouverte, vérifie le
   compte démo avant et après lecture et publie `native.json`. Il sépare deals,
   ordres historiques, ordres en attente et positions. Il ne publie pas de
   constat chiffré sans identité confirmée ou si la lecture MT5 échoue. Il
   marque l'historique « non attesté » tant que sa couverture complète n'est
   pas établie : le succès de `HistorySelect` seul ne fournit pas cette preuve.
2. Python consomme l'export, garde le registre, le rapprochement, le calendrier
   et la politique à 2 %. Il remplit `panel.tsv` pour l'affichage sans arrondir
   les données avant le calcul. Un état indisponible est écrit aussi quand un
   rapport nominal ne peut pas être produit. Aucun processus permanent installé.
3. Le panneau ne montre plus de chiffre actif si le compte ne correspond
   plus, le fichier est invalide, vient du futur ou a plus de 120 s d'âge.
   Il peut indiquer « collecte MT5 disponible · analyse en attente » avant le
   démarrage de Python. Si les données sont insuffisantes, pas de score ni
   d'ajustement dynamique inventé ; une part neutre éventuelle est étiquetée
   comme telle. Calendrier indisponible ≠ aucune annonce.

## Validation avant remise

Tests Python sur échec de transport, provenance, conversion horaire, fichier
partiel, expiration, risque connu/inconnu, quatre robots et noms accentués.
Compiler le source natif avec un MetaEditor isolé, sans toucher aux EA ou au
profil principal. Vérifier visuellement le rendu, l'absence de contrôles,
l'actualisation, la taille et la disparition des objets à la désinstallation,
dans une instance isolée et sur données fictives ou démo vérifiées. Sans
exécution isolée observable, livrer le source et dire exactement quels
contrôles restent à faire ; ne pas prétendre avoir testé l'interface en direct.
