# Scraper Gold — qualification sur les ticks réels du démo

**Question.** Le moteur dédié, piloté par les ticks réels lus sur le compte
démo, reproduit-il le comportement du robot natif ? Ce n'est pas encore une
mise en service : aucune écriture de courtier n'est engagée ici.

## Méthode

Lecture seule depuis le terminal portable dédié `MT5-sg`, compte
**démo** `OANDATMS-MT5:62644067` vérifié, pont en lecture seule, aucun ordre.
La capture pagine des fenêtres qui se recouvrent, se reconnecte au milieu et
répète le dernier échantillon pour prouver l'ordre et l'absence de doublon.
Elle conserve `time_msc`, le temps serveur brut, Bid/Ask/Last, les drapeaux et
les volumes. Un curseur (`ctb/scraper_gold_ticks.py`) refuse tout trou,
chevauchement modifié ou retour en arrière.

Le rejeu « ticks observés » (`engine.replay(observed_ticks=...)`) consomme une
minute de décision **une seule fois, sur sa première cotation**, garde l'ordre
à la milliseconde et n'invente ni requête de séance fermée ni annulation de fin
de test. Le flux M1 historique et ses régressions sont inchangés.

## Résultat — 2026-12-07, 00:11 → 13:20 (horloge MT5)

722 332 ticks recolés (extraits 00:11-01:17 et 01:16:50-13:20). Le rejeu
retrouve **16/16 événements natifs** sur l'heure, le type, la référence, le
prix, le lot, le moteur, le sens, le SL et le TP, y compris :

- les cinq poses du matin (C/D vente 00:15, A vente 01:00, B vente 01:15,
  B achat 04:00) ;
- le refus de marge C achat à 07:00, l'annulation puis la pose D vente ;
- la pose C vente à 12:00 ;
- le **fill** à 13:03:51, le **déplacement de stop** à 13:03:59 et la **sortie
  au stop** à 13:04:09.

### Écarts connus

- Les colonnes Bid/Ask du **rapport natif** diffèrent de la cotation tick
  capturée (jusqu'à ~1 à 10 cents selon la pose). Ce sont des colonnes de
  journal, pas un comportement : les niveaux, les ordres et les positions
  coïncident.
- Le prix de sortie au stop diffère de **3 cents** : natif 3756,22 contre
  candidat 3756,19 (le candidat sort au prix du stop, le natif au prix de
  remplissage).

## Limites

- La capture est un échantillon d'une journée, pas une garantie de couverture
  continue sur toutes les séances.
- Aucun pont d'exécution n'est encore testé : poser/annuler des ordres en
  attente et modifier un stop pour GOLD.pro n'existent pas côté bridge.
- En conséquence, `GOLD.pro` reste **`not_qualified`** pour les ordres : le
  sélecteur l'affecte, mais aucun ordre n'est envoyé.

## Preuves

Stage scellé `gold-tick-qualify.eP1CF05R/sealed` (3 fichiers vérifiés) :
manifestes des deux extraits et `qualification.json`. Empreintes des ticks :
`open` `4255fc28…`, `day` `f84122f9…` ; ordre des lignes `09ccca19…` et
`6b3d17ae…`. Aucun ordre, aucun changement du terminal principal, de
l'Auto-trade ni du catalogue Backtest.
