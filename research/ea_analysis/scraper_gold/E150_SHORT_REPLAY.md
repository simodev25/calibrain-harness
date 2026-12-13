# E150 — réduire le scénario avant de retester la marge

Suite d'[E148–E149](E148_B_MARGIN.md) : le changement global de taille B perturbe les poses antérieures. Tester le preset de référence sans changer la taille, sur `GOLD.pro` M15 dans `MT5-sg`, à partir du **12**, du **15** puis du **16 juin**, jusqu'au 11 juillet exclu. Seule la date de départ change. Même binaire, 95 entrées, cotations, délai, dépôt et levier ; aucune modification d'historique.

- [x] Vérifier E149 et capturer les trois rapports natifs.
- [x] Au 16/06 à 13 h, comparer le retrait **C achat 4 365,76**, la **vente B 4 308,41**, l'absence d'achat B, le carnet et les positions. Comparer aussi les événements antérieurs du même jour, les cotations et le budget. Un préfixe différent n'est pas assimilé à un écart de marge.
- [x] Si un contrôle réduit conserve le contre-exemple et un état comparable, tester une réserve d'un autre moteur ; sinon isoler le signal B, sans conclure pour le preset complet. Séparer preuves natives et hypothèses du témoin Python.
- [x] Sceller les preuves E150 et vérifier le retour à l'état initial de `MT5-sg`.

Budget initial : trois passages natifs et comparaison hors ligne. SG-V1, Backtest et terminal principal exclus.

## Résultat E150

| Départ | Même contre-exemple à 13 h ? | Premier écart de marché MT5/Python |
|---|---|---|
| 12/06 | Oui : même inventaire par moteur/sens/prix, aucune position, mêmes cotations, retrait C puis vente B | 65 événements exacts, puis achat B en trop à la place de la vente |
| **15/06** | **Oui**, mêmes critères ; 10 151,18 USD à plat | **43 événements exacts**, y compris le retrait C, puis achat B en trop à la place de la vente |
| 16/06 | Non : mêmes prix en attente, mais l'achat C a été posé à 00:05 ce jour-là ; aucune échéance à 13 h | 262 événements exacts, puis nettoyage férié du 03/07 hors modèle ; pas un substitut à la cible |

Le 15/06 est le contrôle réduit retenu. L'accord `65/43/262` porte sur le cycle de marché comparé et exclut le journal des refus.

**Contre-exemple à une priorité fixe.** Dans ce même passage, le **18/06 à 17 h**, MT5 retire un achat C échu puis pose **B achat 4 378,12**. Le budget indicatif passe de **11 269,29** à **8 970,47 USD** pour **10 544,45 USD** disponibles. « B achat est toujours évalué avant l'expiration de C achat » est donc incompatible avec ce cas si le budget en vigueur est celui testé. La même structure existe le 11/06 à 03 h dans le passage long. Aucun ordre global n'est changé.

## E151 — modifier la réserve D sur le contrôle réduit

Ne changer que `InpBalanceRefScrapD=1500` ou `1600`, sans modifier le lot B. Sur le contrôle, D porte un achat à **4 512,82**, `0,101` lot, posé à 22:15. À solde constant, **1500** donne `0,067` : les deux entrées B devraient être finançables ensemble après le retrait C, mais pas l'achat seul avant. **1600** donne `0,063` et rendrait aussi l'achat finançable avant C. Attention : le contrôle contient un refus D dès 00:05 ; une pose anticipée peut empêcher la comparaison. Un bras secondaire `InpBalanceRefScrapB=1220` sur cette fenêtre teste la réduction déjà interdite par l'événement du 11/06, maintenant absent par construction ; il doit satisfaire les mêmes critères stricts de préfixe et de carnet. Aucun seuil à porter si les conditions ne survivent pas.

**Résultat E151.** À 1500 et 1600, D pose la vente **4 025,44** dès le 15/06 à 00:05, après quatre événements de marché comparables ; l'ordre de vente D renouvelé est encore en attente le lendemain à 13 h, en plus de l'achat D. La concurrence reste donc différente. Avec B à 1220, après douze événements comparables, la vente B **4 172,59** avance de 10:45 à **10:30** le 15/06 ; aucune action à 13 h le lendemain. Aucun de ces passages ne tranche au tick cible.

## E152 — neutraliser la vente D initiale et tester la réservation de nuit

Aucune vente D n'est acceptée avant la cible dans le contrôle 15/06. Tester `InpDirectionScrapD=1` (achat seul) comme contrôle de recherche : exiger que tout le préfixe de marché reste identique **jusqu'aux poses de 13 h**, le refus journalisé à minuit étant hors projection. Si ce contrôle passe, varier uniquement `InpBalanceRefScrapD` à **1470, 1490, 1500**. Cette plage vise le besoin **au nouveau premier créneau pertinent, 01 h 15** : **10 159,64 / 10 137,08 / 10 114,51 USD** estimés au même carnet, solde **10 151,18 USD**. Le levier de taille pourrait donc ouvrir l'achat B plus tôt qu'à 13 h ; si son prix et son instant sont confirmés à préfixe comparable, le diagnostic obtenu est un seuil local d'admission, pas une explication complète de l'arbitrage de 13 h.

**Résultat E152 : contrôle conservé, effet causal un jour plus tôt.** D achat seul conserve **44/44 événements de marché** jusqu'à la vente B du 16/06 à 13 h incluse, hors refus. En revanche, chacun des trois lots allégés déclenche une **vente B à 4 172,59 le 15/06 à 01 h 15**, après les quatre mêmes placements du contrôle (hors volume D). Les quatre états sont plats, mêmes pendings en prix et sens, **10 000,00 USD** de solde. Les trois poses ont le même Bid/Ask de décision (**4 283,12 / 4 283,58**). Le seul lot différent est celui de l'achat D : `0,100` → `0,068 / 0,067 / 0,066`. Le besoin indicatif pour B vente passe de **10 619,38 USD** à **9 921,62 / 9 899,82 / 9 878,02 USD**. MT5 pose la vente dans les trois bras allégés au lieu du silence. Aucun `10019` silencieux n'est reconstruit.

Ce résultat établit un effet de la taille de l'ordre D sur l'admission de B **au premier créneau du 15/06**. Il ne valide pas le facteur de marge sur toutes les entrées, ni la priorité achat/vente à 13 h le lendemain : les variantes ont divergé avant. **Ne pas poursuivre le balayage de lots globaux.** Reprendre le contrôle du 15/06 et isoler la sélection de B (phases + candidat achat, éventuellement B achat seul avec vérification explicite des décisions des autres moteurs). Ne pas réintégrer la variante de recherche au Bid déjà réfutée dans [E147](E147_B_QUOTE.md).

**Vérifications.** Rapports, configurations, journaux et comparaisons E150/E151/E152 conservés dans `sg-e150.SQoQEi/native-evidence`, `sg-e151.OMOH3K/native-evidence` et `sg-e152.wW82xB/native-evidence`. Les trois groupes utilisent le cache courtier en lecture, sans symbole temporaire ni ordre sur le compte. Preset dédié restauré après chaque groupe, empreintes protégées vérifiées. Suite Python **1 175 réussis, 2 ignorés**. Aucun changement de code de production, SG-V1 et Backtest non utilisés.
