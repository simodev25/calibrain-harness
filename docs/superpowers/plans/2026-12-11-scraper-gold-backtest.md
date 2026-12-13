# Scraper Gold — plan de validation et d’intégration Backtest

> **Exécution :** reprendre directement dans la branche locale avec
> `executing-plans`. Cocher chaque étape après vérification ; ne pas intégrer
> le prototype C vente au catalogue.

**But :** rendre le preset complet Scraper Gold sélectionnable et exécutable
dans **Calibrain Harness → Backtest → Backtest model**, après parité observable
avec MT5 sur une période indépendante.

**Architecture :** le moteur Python prend des données historiques et un preset
figés et produit sa propre trace. MT5 reste la référence de comparaison, jamais
une entrée du moteur. Backtest réutilise son orchestration et son journal avec
un moteur local de simulation distinct des fournisseurs Jev et Laya.

**Technos :** Python/pytest, MT5 Strategy Tester (`MT5-sg`), API et interface
Backtest existantes (aiohttp, Next.js).

**Contrat :** [mission Scraper Gold](../../../research/ea_analysis/scraper_gold/MISSION.md)
et [dernier rejeu E115](../../../research/ea_analysis/scraper_gold/E115_REPLAY.md).
Pas d’échéance fixée. Les premières expériences ont un budget borné en passages ;
le délai du portage complet dépend des écarts natifs encore inexpliqués.

## Contraintes et points de contrôle

- EdgeLab Scraper Gold v3.9, build 6380, `GOLD.pro` M15, OHLC 1 minute,
  délai 100 ms, dépôt de 10 000 USD, levier 1:100 et preset complet pour la
  validation. Les diagnostics isolés n’en tiennent pas lieu.
- Tests natifs uniquement dans `MT5-sg`, après contrôle de disponibilité du
  testeur et de l’environnement démo. Ne pas lancer `run_scraper.sh`, modifier
  l’historique `GOLD.pro`, toucher au terminal principal ou à son Auto-trade,
  ni envoyer un ordre à un compte connecté. Aucun commit/push demandé.
- Validation stricte, ordre intraseconde conservé : aucun assouplissement de
  la comparaison, aucune date ou ticket natif codé dans le moteur.
- À tester explicitement : renouvellement à spread élevé vs échéance ; coûts
  sur position portée ; ordre des décisions de deux moteurs au même tick ;
  répétabilité du natif ; historique incomplet ou symbole hors périmètre dans
  Backtest. Un écart documenté n’est pas un écart résolu.

## 1. Prochaine action : E116, isoler le retard du 17 janvier

**Entrées disponibles :** bundle scellé E107 et cache M1 de `MT5-sg`. **Code :**
`research/ea_analysis/scraper_gold/e107_replay.py`, `scheduler.py` et
`tests/test_scraper_gold_autonomous.py`. **Budget initial :** un contrôle et
deux variantes ; ne pas étendre la fenêtre pour un échec du contrôle.

- [x] Réserver dans `MISSION.md` une fenêtre de validation jamais utilisée
  pour déduire ou tester une règle. Vérifier seulement disponibilité du flux,
  de la chauffe et du testeur ; ne pas consulter les sorties de cette fenêtre.
- [x] Rejouer E107 **sans modification** sur un symbole personnalisé du testeur
  dédié. Vérifier preset, historique normalisé et les 146 événements ordonnés
  après normalisation du nom du symbole. Ne pas interpréter les variantes si
  le contrôle ne reproduit pas la pose du **17/01/2025 à 08:45** et son état.
- [x] Sur deux copies de ce témoin, ne changer que le plus bas M1 de **08:44** :
  **2 710,25** dans le bras haut, **2 710,01** dans le bras bas (l’ancre est à
  **2 710,02**). Garder OHLC par ailleurs, spread et volume identiques. Exiger
  le même préfixe et la même branche libre avant ce changement. Relever aussi
  le silence à **08:30**, qui exclut un repli systématique vers un pivot lointain.
- [x] Départager les hypothèses. Si éloigner le bas supprime la pose à 08:45
  et le franchir la conserve, tester une invalidation sensible à la proximité
  sur d’autres cas avant toute règle globale. Si le bras haut conserve la pose,
  tester séparément la cotation d’ouverture ou l’état mémorisé après la sortie.
- [x] Écrire et voir échouer le test correspondant à la règle effectivement
  discriminée, puis implémenter la correction minimale. Rejouer E107, E109/E110
  et les régressions de spread. Objectif E107 : **146/146 sur le flux non modifié** ;
  le swap reste un contrôle comptable séparé. Consigner le résultat dans
  `E115_REPLAY.md` ou son rapport de suite, même si l’hypothèse est réfutée.

## 2. Fermer la comptabilité de C

**Entrées :** deals HTML d’E107 disponibles ; taux, calendrier et assiette
historiques du swap à vérifier. **Budget initial :** un contraste intrajournalier
et un contraste de position portée, sans supposer le traitement du mercredi.

- [x] Mesurer dans le testeur dédié ce qui distingue le témoin sans report de
  la position portée (heure de rollover, taux et multiplicateur observables).
  Rapprocher au centime les profits, swaps et commissions par deal, et le
  moment où leur montant impacte le solde utilisé pour les lots.
- [x] Ajouter un test rouge/vert qui distingue **0,00 USD** sans report du
  **+0,68 USD** de l’exemple E107 à partir de données de coût, pas d’un ticket.
  Rejouer E107 : solde final **9 895,02 USD**, mêmes volumes et aucune position
  ouverte. Si le taux historique n’est pas observable, signaler la couverture
  manquante au lieu d’injecter un montant lu dans le rapport.

## 3. Étendre au preset complet

**Entrées :** rapports dédiés E85/E92/E103 et archives SG-REF-1/2/4 disponibles.
**Code concerné :** `scheduler.py`, `position_replay.py` ; utiliser les audits
`rank_audit.py`, `admission_audit.py` et `tick_audit.py` comme témoins seulement.

**Avancement partiel :** C achat + vente reproduit 414/414 sur le bras
commun de janvier. Les témoins isolés [B](../../../research/ea_analysis/scraper_gold/E128_B.md)
et [A/D](../../../research/ea_analysis/scraper_gold/E137_AD.md) ne sont pas
encore raccordés au moteur Backtest. Un témoin de recherche commun A+D
reproduit 174/174 événements projetés (un refus `10019` hors projection),
sans validation du preset complet A/B/C/D.

**E144 :** un premier [témoin A/B/C/D](../../../research/ea_analysis/scraper_gold/E143_E144.md)
reproduit les 502 événements de marché projetés et les placements détaillés
sur janvier, hors refus `10019`. Le transfert sur SG-REF-2 reste en écart ;
ni SG-V1 ni le catalogue n'ont été ouverts.

**E145 :** [ordonnancement et marge en juin](../../../research/ea_analysis/scraper_gold/E145_JUNE.md).
L'échéance D doit libérer le budget avant la décision B dans le cas du
10 juin ; ce changement du témoin préserve janvier et porte le préfixe
de SG-REF-2 à 183 événements projetés. Le 16 juin, le natif admet B vente
alors que le témoin admet B achat, avec un seul des deux finançable.

**E146–E147 :** [seuils C/D vente](../../../research/ea_analysis/scraper_gold/E146_SELL_AGE.md)
confirmés à 199/200 et 234/235 H1 ; la borne C est portée et ses trois bras
de janvier restent exacts. [Le changement de ±1 c du Bid](../../../research/ea_analysis/scraper_gold/E147_B_QUOTE.md)
ne modifie pas l'achat B manquant : le témoin rétrospectif à 462 événements
n'est pas retenu. Tester ensuite la marge à préfixe comparable.

- [x] Ajouter **C achat**, puis **B**, **A** et **D** ; pour chaque ajout, mesurer
  ses poses, annulations et réarmements séparément avant de le brancher au
  carnet commun. Tester un cas de concurrence où la première décision modifie
  l’admission de la seconde. Conserver la paire janvier E85 (avec/sans B) comme
  régression, pas comme validation indépendante.
  *Porté dans `engine.py` (E161) avec tests rouges/verts et test de parité
  native sur SG-REF-2 (trace et solde exacts).*
- [ ] Isoler le refus B `10019` à froid et le silence à chaud. Pour distinguer
  solde, marge libre et cumul interne, choisir un état avec position ouverte
  où les formules prédisent des décisions opposées ; ne pas déduire une formule
  d’un groupe où toutes les variantes acceptent.
- [x] Tester séparément les nettoyages fériés et le nettoyage sensible à la
  vitesse de l’agent (E84). Si deux runs identiques divergent, identifier et
  contrôler la variable avant de prétendre rejouer exactement. Ne pas coder
  les dates observées ni supprimer le nettoyage du contrat.
  *Fériés modélisés (E158). E162 : deux passages natifs normaux supplémentaires
  divergent au même événement 1 711 avec des soldes différents — la fenêtre de
  deux ans n’est pas reproductible même à vitesse normale. Aucune parité exacte
  revendiquée dessus.*
- [x] Faire tourner le preset complet sur les archives de régression. Pour
  chaque premier écart, consigner l’état avant décision, la catégorie (signal,
  exécution, portefeuille ou horloge), le test discriminant et la régression.
  *`engine.py` (E161) + E164 : SG-REF-2 **2 786/2 786** et **22 262,74 USD**,
  `june-warm` 599/599, E150 day12/15/16 480/455/399, janvier 502/502 et
  491/491 — tous exacts en événements et soldes. E84 en écart (E162).*

## 4. Valider indépendamment avant publication

- [ ] Figer version du moteur, preset effectif, historique et chauffe, et
  schéma de comparaison. Sur la période réservée, sceller deux passages MT5
  identiques avant score du modèle. Garder les chemins et empreintes.
  *E163 : SG-V1 (2024.09.02→2024.12.02) scellée **stable** (2 × 1 389
  événements, 10 399,04 USD). E167 : le rejeu autonome y est désormais **exact
  (1 164/1 164, 10 399,04 USD)**, comme les sept bras de développement. E168 :
  une **nouvelle** fenêtre (2024.03.04→2024.06.04) scellée stable (2 × 2 591
  événements, 10 522,23 USD) — le rejeu y est désormais **exact (2 591/2 591,
  10 522,23 USD)** après E169–E180. Une **seconde** fenêtre vierge E177
  (2024.06.05→2024.09.02, 2 × 1 759 événements, 9 899,05 USD) est scellée : le
  rejeu y atteint 281/1 758. Elle a
  servi à identifier deux règles et devient régression. Validation indépendante
  **non obtenue** ; une période vierge reste nécessaire.*
- [ ] Comparer le rejeu autonome à la référence stable : **zéro événement en
  plus, manquant, déplacé ou différent**, avec annulations, refus observables,
  fills, SL/TP, coûts et solde. Si la trace diffère ou le natif n’est pas stable,
  ne pas publier ; une période utilisée pour corriger devient une régression.

## 5. Ajouter Scraper Gold à Calibrain Harness

**Points d’intégration à préciser après validation :** `ctb/backtest/routes.py`
et `runtime.py` pour accepter le modèle `scraper-gold`, `service.py` et
`journal.py` pour prévisualisation/lancement/historique de simulation locale,
`web-next/lib/backtest.ts` et `web-next/components/Backtest.tsx` pour le sélecteur.
L’interface exacte du moteur se fige après le jalon 4 ; ne pas le faire passer
pour un fournisseur Jev/Laya afin de contourner les contrôles de disponibilité.

- [x] Côté API, test rouge/vert : `scraper-gold` accepte `GOLD.pro`/`15`, refuse
  un autre symbole ou une autre cadence, et n’autorise pas le lancement avec
  données incomplètes. Aucun appel de modèle ni accès à des fonctions de trading.
  *`ctb/backtest/scraper_gold.py` (moteur local, tarif nul, worker de période) ;
  câblé dans `runtime.py` (manifeste, `provider_for`, worker qui dispatche) et
  `routes.py` (portée `GOLD.pro`/M15). Test `tests/test_scraper_gold_backtest.py`.*
- [x] Côté écran, test rouge/vert : sélectionner **Scraper Gold**, prévisualiser
  une période, lancer le run, retrouver les événements dans son résultat puis
  rouvrir le run depuis l’historique. Les résultats et chemins Jev/Laya restent
  inchangés. Utiliser une fixture historique hors ligne pour le test d’intégration.
  *Option « Scraper Gold · local replay » et garde de portée dans
  `Backtest.tsx`/`backtest.ts` ; `tsc --noEmit` propre. Le parcours navigateur
  reste à jouer.*
- [ ] Vérifier la suite Python (`.venv/bin/python -B -m pytest -q tests`), les
  tests de l’interface (`npm --prefix web-next test`) et le parcours navigateur,
  puis documenter périmètre et commande de reproduction.
  *Suite Python : **1 349 réussis, 2 ignorés** (dont 77 tests Backtest).*

> **Écart au jalon 4.** L’intégration a été demandée explicitement alors que le
> verdict de parité indépendante n’est pas atteint (E183, 1 549/1 847). Le modèle
> est donc exposé comme **rejeu de recherche** (couverture 11/12 références
> scellées), jamais comme égal au natif.

**Livraison :** option visible, backtest lançable et résultat consultable, preuves
de parité liées au modèle. Si un mécanisme de MT5 demeure non reproductible,
livrer le diagnostic et le test de reprise, pas une version présentée comme égale.
