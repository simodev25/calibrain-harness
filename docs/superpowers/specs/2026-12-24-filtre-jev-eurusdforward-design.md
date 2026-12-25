# Filtre JEV sur les entrées d'EURUSDForward — design

**Objet** : test demandé par le propriétaire le 24/12/2026 — « demander à JEV s'il
valide le trade ; si oui on entre, sinon on n'entre pas » — appliqué en **rejeu**
(aucun trade live) aux ordres d'EURUSDForward sur novembre 2026. Approche validée
par le propriétaire : rejeu sur le passé, EURUSDForward, novembre ; modèle **Jev
1.16** précisé ensuite par le propriétaire.

## Décisions fixées avant toute lecture des résultats

- **Modèle** : `typesafe/jev-1.16` (choix du propriétaire). Si OpenRouter refuse ce
  slug à la sonde du Task 3 : **STOP et rapport** — pas de substitution silencieuse.
- **Fenêtre** : 2026.11.01 → 2026.12.01, `EURUSD.pro` M15, ticks réels (Model=4),
  lab isolé `forward-risk050-native-EURUSD_pro-a1` (108 mois de ticks), garde
  désactivé (solo testeur, aucun registre), risque 1,00 % (réglage du graphique
  démo), dépôt 10 000 EUR.
- **Candidats** : tous les ordres stop posés par l'EA dans la fenêtre (remplis ou
  expirés), avec prix/SL/TP exacts lus dans la table des ordres du rapport testeur.
- **Question JEV** : scénario du côté de l'ordre ; barrières SL/TP exprimées en %
  de l'entrée (le `build_questions` existant, `sl_bp`, `tp_bp`, `horizon_min`) ;
  horizon = minutes entre l'heure de l'ordre et 22:45 heure du rapport le même jour
  (= 16:45 NY, le plafond de sortie du robot ; décalage NY↔Paris de 6 h en
  novembre, EST). Ruling du plan : le point de décision est le **remplissage**
  de l'ordre (l'état JEV au fill), pas le posage — les ordres non remplis sont
  hors champ.
- **Règle de validation figée** : JEV valide ⇔ P(target_first) > P(stop_first),
  lue sur le bracket du côté de l'ordre. Un appel JEV par heure de décision
  (l'appel couvre les deux côtés) ; seul le côté de chaque ordre est lu.
- **Clé et coût** : `OPENROUTER_API_KEY` du `auth.json` de la machine (accord du
  propriétaire), injectée en variable d'environnement du seul processus d'appel,
  jamais affichée ni journalisée. **Plafond dur : 0,50 $** au total ; chaque appel
  archivé avec son coût réel (`charge_microusd`).
- **Résultat** : P&L du rejeu filtré (ordres remplis ET validés) contre non
  filtré ; les ordres validés-non-remplis sont comptés à part (aucun effet P&L) ;
  rapport court dans `docs/recherche/` + inscription au ledger.

## Non-objectifs

- Aucune preuve statistique (échantillon : quelques fills réels sur le mois).
- Aucun ordre réel, aucun trade manuel ; le protocole forward JEV (débuté le
  07/12/2026) n'est ni consulté ni modifié — le test porte sur le passé.
- Pas d'adaptation GBPUSD ou d'autres robots (hors périmètre JEV aujourd'hui).

## Contraintes chantier

- Sources SBG2 et MAIN intacts ; code local non commité ; labs validés par
  `get_lab` ; préflight tolérant aux redémarrages du terminal par le propriétaire
  (le lab reste strictement isolé).
