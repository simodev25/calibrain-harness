# USD/JPY + Nikkei : premier relevé de la double impulsion figée

**But.** Observer la [double impulsion](../../recherche/2026-12-23-usdjpy-nikkei-optimisation-entrees.md)
sur des dates qui n'ont pas servi à choisir ses seuils. Premier relevé
historique retardé : du **1er novembre au 23 décembre 2026 inclus**, sur
les séances déjà terminées au moment de figer ce document. Ces dates ne
sont pas présentées comme des signaux enregistrés en temps réel.

## Règle inchangée

- `USDJPY.pro` et `JP225.pro`, mêmes jours bancaires japonais et mêmes
  [barres M1/cotations](2026-12-23-usdjpy-tokyo-nikkei-confirmation-design.md).
  À 09:30 JST, même signe non nul et amplitudes USD/JPY **et** Nikkei au
  moins égales à leurs médianes respectives des 60 séances appariées
  précédentes. Les 60 dernières séances appariées jusqu'au 31 octobre
  initialisent la fenêtre. Chaque nouvelle séance admissible, y compris
  sans trade, entre dans la fenêtre uniquement après sa décision.
- Premier prix exécutable entre 09:30:01 et 09:30:05 ; sortie au premier
  prix au moins 15 minutes après l'entrée, délai maximal de cinq secondes.
  Achat à l'ask, vente au bid ; aucun TP, SL ou changement de seuil ajouté.
  Les séances incomplètes sont comptées et n'alimentent pas les seuils.
- Comparer sur les mêmes séances USD/JPY seul, USD/JPY confirmé par le
  Nikkei, et double impulsion. Comptabiliser les abstentions à zéro et
  afficher le net bid/ask et le stress fixe de +1,7 pip par trade pris.

## Lecture

Consigner la couverture, les seuils quotidiens et les dates retenues.
Le PF est descriptif pour ce petit lot ; **pas de verdict sur PF ≥ 1,30
avant au moins 100 opérations nouvelles**. À cet effectif, exiger aussi un
net stressé positif et un avantage sur les témoins, avant tout nouveau
travail portefeuille. Aucun ordre, EA, signal d'annonce, changement des
trois Forward, ni de leur plafond de **2 % partagé**. Pas de service
automatique attaché au démo.
