# Le carnet natif n'est pas une simple interdiction de doublons

**Objet : les placements acceptés de Combo Scalper Mode 38, branche SL 3,00 / TP 10,00 sur GOLD.pro.** Un accord est un ticket à la même minute courtier, dans le même sens, au même prix demandé au centime (appariement 1:1). Ce n'est pas une mesure de gains ou de trades exécutés. Les périodes de comparaison avaient déjà été examinées ; le test final réservé n'a pas été ouvert.

## Ce que font les tickets natifs

Le [registre](native_book.json) réconcilie les **3 907 tickets** de cette branche avec le HTML des ordres, les déclenchements et les retraits du journal du testeur : **1 682 exécutés, 2 225 annulés et zéro expiration explicitement journalisée** pour ce run 2018–25. Sur les annulations, 546 sont explicitement attribuées à la marge et 4 à la fin de test. Une annulation sans motif n'est pas reclassée comme une expiration. Le sell-stop de la capture GOLD ALL, qui avait expiré, n'appartient pas à cette population.

- Un ordre peut rester plusieurs jours : sur 2018–21, les 636 exécutés avant la coupure attendent en médiane **36 h 41** ; le ticket d'achat nº 5832 est posé le 1er mars 2019 à 09:15 au prix de 1 325,29, et exécuté le 3 juin à 19:51:20. Une durée unique de 205 heures ne décrit pas ce comportement.
- Des doublons sont **voulus ou, au minimum, acceptés** : sur l'apprentissage, le nombre médian de tickets présents dans la direction qui vient de placer est 3, sur **2 niveaux distincts**. On observe jusqu'à deux tickets en même temps sur un même prix et dans un même sens. Un exemple est fourni ci-dessous.
- **Remplacement asymétrique.** Sur les 645 annulations sans motif journalisé de la cohorte 2018–21, 482 ont de nouvelles poses du même côté à la même seconde ; dans **478/482** cas, *tous* les nouveaux niveaux sont plus bas pour un achat, plus hauts pour une vente. En 2022–25 : **852/852** tickets annulés remplissant ces conditions ; sur **482** d'entre eux, toutes les lignes de nouvelle pose suivent même l'annulation dans le journal. Ce sont des décomptes de tickets, pas des secondes indépendantes ; la coïncidence n'identifie pas le module ni la cause de chaque remplacement. À l'inverse, sur l'apprentissage, le même niveau revient dans les cinq minutes après 147/396 retraits de marge, contre 0/645 annulations sans motif. La marge est donc une explication distincte à tester, pas un synonyme de recalage des niveaux.
- Exemple opposable : **5 janvier 2022 à 21:35**, l'achat en attente nº 19543 à **1 829,80** est annulé, et le journal montre des buy-stops à **1 827,64, 1 828,64 et 1 828,64** la même seconde, après l'annulation. L'ancienne hypothèse d'un seul ticket autorisé par niveau ne peut pas produire ce lot de trois.

## Essai Python autonome

Les [règles V4](BOOK_PROTOCOL.md) gardent les fenêtres M5, les extrêmes des 96 M15 closes et le seuil de V3. Le modèle ne lit **ni les heures natives, ni les tickets natifs** pour faire ses propositions. Chaque carnet retire un ordre à la première touche en données M1 (approximation bid/ask) ; cela ne prouve pas qu'un broker l'aurait exécuté. Pas de simulation du compte, des positions ouvertes après la touche, ni des autres sous-stratégies. Le plafond de durée V4 est une hypothèse ; l'[addendum V4b](REPLACEMENT_PROTOCOL.md) teste séparément les trois emplacements sans expiration avec remplacement vers l'intérieur.

| Branche 3/10, 2022–25 · 2 227 poses natives | Propositions | Accords exacts | Faux signaux | Précision | Rappel |
|---|---:|---:|---:|---:|---:|
| V3, sans carnet | 23 038 | 1 157 | 21 881 | 5,0 % | 52,0 % |
| Bloquer le même prix en attente, 205 h | 14 631 | 1 047 | 13 584 | 7,2 % | 47,0 % |
| Trois emplacements par sens, 205 h | 1 504 | 628 | 876 | 41,8 % | 28,2 % |
| Trois emplacements, remplacement vers l'intérieur, sans durée maximale | 21 994 | 1 241 | 20 753 | 5,6 % | 55,7 % |

**La mémoire seule retire 8 297 faux signaux, mais aussi 110 bons placements**. Trois emplacements à 205 h augmentent nettement la précision, au prix de beaucoup d'ordres manqués. Les durées témoins 72 et 240 h donnent respectivement **34,9 % / 39,1 %** et **42,3 % / 26,4 %** (précision / rappel). Remplacer dans les deux sens plutôt que vers l'intérieur retrouve exactement les mêmes 1 241 accords avec 18 faux positifs supplémentaires ; la direction de remplacement est observable mais elle ne suffit pas à décider *quand* changer de niveau.

| Contrôle sur le run 2026 · 3 036 poses acceptées | Propositions | Accords exacts | Faux signaux | Précision | Rappel |
|---|---:|---:|---:|---:|---:|
| V3, sans carnet | 10 242 | 456 | 9 786 | 4,5 % | 15,0 % |
| Bloquer le même prix, 205 h | 6 785 | 287 | 6 498 | 4,2 % | 9,5 % |
| Trois emplacements, 205 h | 962 | 134 | 828 | 13,9 % | 4,4 % |
| Remplacement vers l'intérieur, sans durée maximale | 10 132 | 352 | 9 780 | 3,5 % | 11,6 % |

**Diagnostic sur le carnet réel, après les prédictions.** En 2022–25, sur 21 881 faux signaux V3, **5 153** trouvaient déjà le même sens/prix en attente au début de la minute ; **10 076** trouvaient soit ce doublon, soit au moins trois tickets du même côté. Ce dernier état était également présent pour **177/1 157 vrais positifs**. Ni le chevauchement ni le plafond ne sont donc des veto absolus ; voir le JSON pour les résolutions à l'intérieur de la même minute.

**Test des refus de volume en 2026.** Le run contient 18 499 messages de refus `Volume limit reached` avec la signature 3/10 (17 958 clés distinctes minute/sens/prix). Ce ne sont pas 18 499 ordres acceptés ni des trades. Priorité aux accords avec les poses acceptées : parmi les **9 786** autres propositions V3, **267** correspondent exactement à une tentative explicitement refusée pour volume. Les **9 519** autres ne sont pas expliquées par ce rapprochement. Les vérifications de marge internes qui ne donnent pas un niveau précis ne sont pas assignées à un ticket. Un chiffre de refus élevé, à lui seul, ne rachète pas les faux signaux du modèle.

**Verdict :** la mémoire est nécessaire pour comprendre la trajectoire des tickets, mais aucun des modèles testés ne franchit simultanément 50 % de précision et 50 % de rappel sur les deux périodes. Le besoin suivant est de distinguer les motifs de *retrait et de réarmement par emplacement*, y compris les blocages de marge et de volume, plutôt que choisir une durée qui rend le PF séduisant. Aucun PF de clone ni ordre exécuté sur un compte.

## Reproduction hors ligne

Depuis `calibrain-harness` :

```sh
python3 -B -m research.ea_analysis.beaver.native_book --verify
python3 -B -m research.ea_analysis.beaver.pending --verify
python3 -B -m research.ea_analysis.beaver.replacement --verify
python3 -B -m research.ea_analysis.beaver.rejected --verify
```

Les caches 2018–25, le rapport `GB_2018_2025.htm` et le journal du testeur restent lus à leur emplacement local. **Incident reproductibilité :** le cache 2026 du terminal a changé de SHA-256 entre le premier score V4 et sa vérification. La cause n'a pas été établie. Le premier score est conservé sous `results_pending.json`. Une copie figée du nouveau cache (SHA-256 `06c3a52f384ca0725e3add0aa7a7379d74b3a4fbfb91f36d823d95f027309eba`) a été sauvegardée dans `data/research-lab/beaver_pending/2026.hcc` ; seuls les prix antérieurs au 5 décembre sont simulés. Les 8 autres hashes sont inchangés. Les compteurs V3 et **toutes les statistiques par période de V4** concordent entre les deux versions. Les commandes courantes utilisent la copie figée ; pour la déplacer, fournir `--current-year-cache CHEMIN/2026.hcc`.

[Registre des tickets](native_book.json) · [V4 et témoins](results_pending_pinned.json) · [V4b et remplacements natifs](results_replacement.json) · [refus 2026](rejected_volume.json).
