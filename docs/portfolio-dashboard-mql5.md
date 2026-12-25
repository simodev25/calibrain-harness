# Vigie des robots — tableau de bord MT5

La vigie est un **indicateur MQL5 sans bouton**. Elle ne pose, ne modifie et
ne bloque aucun ordre. Le scénario de référence est **2 % de risque théorique
partagé**, pas 2 % par robot ni une limite appliquée au compte. Le calcul
reste celui de [l'observateur Python](portfolio-observer.md).

## Où trouver le code

- [Indicateur `PortfolioDashboard.mq5`](../mql5/Indicators/OpenCode/PortfolioDashboard/PortfolioDashboard.mq5)
- [Binaire `PortfolioDashboard.ex5`](../mql5/Indicators/OpenCode/PortfolioDashboard/PortfolioDashboard.ex5), version 1.03, compilé sous MetaEditor build 6410 sans erreur ni avertissement
- [Collecteur MT5](../mql5/Indicators/OpenCode/PortfolioDashboard/PortfolioCapture.mqh)
  et [rendu `CCanvas`](../mql5/Indicators/OpenCode/PortfolioDashboard/PortfolioView.mqh)
- [Lien Python](../scripts/portfolio-dashboard.py)

Le [plan de conception](superpowers/specs/2026-12-22-portfolio-dashboard-mql5-design.md)
liste les références MQL5 et les règles conservatrices.

## Utilisation, sans toucher aux EA

1. Dans le terminal démo prévu, copier les fichiers `.mq5` et `.mqh` dans
   `MQL5/Indicators/OpenCode/PortfolioDashboard/` via **Fichier → Ouvrir le
   dossier des données**. Compiler l'indicateur avec MetaEditor, ou utiliser
   un `.ex5` issu de la compilation qualifiée correspondante.
2. Ouvrir **un graphique dédié**, puis y attacher `PortfolioDashboard` depuis
   **Navigateur → Indicateurs**. Ne pas modifier le graphique d'un EA. Le
   collecteur crée `MQL5/Files/PortfolioObserver/dashboard-v1/` au premier
   export réussi. Il commence, par défaut, au 20 décembre 2026 à 00h00 heure
   serveur (`InpHistoryFromServer`). La fenêtre du registre Python s'applique
   ensuite. N'attacher qu'une seule instance de la vigie par terminal.
3. Depuis ce dépôt, lancer manuellement le lien de fichiers :

   ```sh
   python3 -B scripts/portfolio-dashboard.py \
     --bridge-dir '/chemin/vers/MQL5/Files/PortfolioObserver/dashboard-v1' --follow
   ```

   `--once` ne génère qu'un rapport ; `--no-calendar` évite tout accès au flux
   d'annonces. `Ctrl+C` arrête Python. Pour retirer le panneau et la collecte,
   retirer **l'indicateur** via la liste native des indicateurs de MT5. Le
   terminal n'est jamais lancé par Python et aucun service n'est installé.

Sur la machine démo configurée le 22 décembre 2026, la Vigie est déjà
attachée au graphique **`AUDUSD.pro` H1** du profil **`VigieDemo`**. Le pont
Python a été lancé pour ce dossier ; ne pas lancer une seconde copie en
parallèle. Les étapes ci-dessus décrivent une installation manuelle ou une
reprise de la liaison si elle est arrêtée.

## Lire le panneau

- **Budget théorique** et barre colorée : cibles d'allocation, pas risque déjà pris.
- **Positions** et **ordres en attente** : deux estimations distinctes dans
  l'en-tête. Le détail par robot additionne ses stops de façon conservatrice,
  sans supposer qu'un ordre annule l'autre. Un stop absent, un contrat non
  valorisable, une conversion manquante ou une cotation ancienne donne
  « Inconnu » ou un sous-total explicitement partiel.
- **Net observé** : P&L des clôtures rapprochées dans la fenêtre configurée ;
  un tiret signifie absence de clôture attribuée, pas de performance confirmée.
- **Historique non attesté** : la collecte native ne déclare pas de couverture
  complète sur le seul succès de `HistorySelect`. Même avec des trades visibles,
  les parts restent neutres, sans score dynamique ni pause suggérée, tant qu'une
  source de confiance ne permet pas de confirmer la couverture exigée par
  l'observateur. L'indicateur n'essaie pas de télécharger les ticks de
  conversion historiques. Ce n'est pas une validation des performances futures.
- **Rafraîchissement** : collecte toutes les 30 s, affichage relu toutes les 2 s
  et lien Python toutes les 30 s par défaut. Un rapport trop ancien, mal formé
  ou du mauvais compte est remplacé par un état d'indisponibilité. Un calendrier
  indisponible n'est pas présenté comme un feu vert.

Pour inscrire un autre robot, copier `configs/portfolio-observer.demo.json`,
ajouter son nom, son magic, ses symboles et ses devises, puis relancer Python
avec `--config chemin.json`. Aucun changement du code de l'EA ni de l'indicateur.
Pour que les conversions soient mesurables, la paire FX exacte doit être
disponible dans les cotations MT5 et déclarée dans `conversion_symbols`.

## Contrats de fichiers

`native.json` contient les faits bruts, datés et rattachés au terminal. Le
service Python normalise le fuseau et publie `panel.tsv` par remplacement
complet. Un verrou réserve le dossier à un seul collecteur et un identifiant
de session associe la vue à la collecte en cours. En cas d'échec connu, le
graphique masque immédiatement le rapport actif ; il attend le rapport de
reprise avant de redessiner des chiffres. Choisir un dossier local de confiance
et ne jamais le partager entre deux comptes. Ces fichiers peuvent contenir
des données du démo ; ne pas les publier.

`mql5/tests/PortfolioDashboardPreview.mq5` est un **script de qualification**
à données fictives, pas un EA à installer auprès de tes robots. Il n'est
compilé que dans un laboratoire isolé pour vérifier les dimensions, l'âge
du rapport, l'absence de bouton et la destruction du canvas.

Commande de qualification (le dossier temporaire doit déjà exister) :

```sh
python3 -B scripts/verify-portfolio-dashboard-native.py --temp-root "$TMPDIR/opencode" --preview
```

Sans `--preview`, la commande ne lance que MetaEditor. Avec `--preview`, elle
utilise un préfixe Wine neuf, sans copier de compte ni de profil, et désactive
les opérations de trading dans la copie de test.

## État de la qualification

- Binaire de la qualification initiale (1.00) : 69 286 octets, SHA-256
  `e652b6b6232d20f3adb0a27888bb84bb4167308b1c0730d1a8b5bdf5a7ae7427`.
  Les sources ont été comparées à celles du laboratoire de compilation :
  **0 erreur, 0 avertissement** sous MetaEditor build 6410.
- Tests Python : **2 186 réussis, 10 ignorés**. Le lien fichiers a été testé
  sur données synthétiques, y compris les refus et le remplacement d'une vue
  valide par un état indisponible.
- **Aperçu graphique non qualifié** : dans la copie portable fraîche sans
  compte, MT5 a chargé le script de prévisualisation mais n'a pas exécuté
  son point d'entrée pendant l'essai. Aucune capture n'a été produite. Le
  rendu sur graphique n'a pas été qualifié par capture. L'installation
  ultérieure sur le démo principal a toutefois confirmé l'indicateur attaché,
  un export frais et un `panel.tsv` valide portant le même identifiant de
  collecte. Cela vérifie le flux réel, pas une mesure de rentabilité.

## Lisibilité sur macOS/Wine — version 1.01

La capture utilisateur a reproduit la superposition : l'ancienne police
suivait le facteur d'échelle du système, alors que les blocs étaient en
pixels fixes. La version 1.01 utilise une police en pixels, mesure les
hauteurs réelles des lignes et n'affiche pas de ligne partiellement visible.
Le risque observé est en haut ; le 2 % partagé est identifié en bas comme
simulation non appliquée. Les données du pont et le comportement des EA
restent inchangés.

- Binaire local : 71 300 octets, SHA-256
  `6874e830e2c5d3ce13652e1ba2c7b12205409161c6feab2831ed8efd3a997e23`.
- Compilation isolée de la 1.01 : 0 erreur, 0 avertissement. Tests de
  géométrie sur le même fichier d'en-tête que l'indicateur avec mesures
  agrandies, espace réduit et barre sans recouvrement. Suite complète :
  2 192 réussis, 10 ignorés.
- Recompilation du seul indicateur dans le terminal démo : 0 erreur, 0
  avertissement, même processus MT5 et mêmes binaires EA. La compilation
  a installé le fichier, mais n'a pas rechargé l'indicateur affiché au
  dernier contrôle. Retirer et rattacher **seulement** `PortfolioDashboard`
  sur `AUDUSD.pro` M15 pour passer à la nouvelle version sans redémarrage.

## Version 1.02 — texte agrandi et attente du score explicite

Les lignes du tableau utilisent 18 pixels en vue standard et 16 en vue
compacte, mesurés comme dans la 1.01 pour ajuster les hauteurs. Le compteur
affiché correspond aux **clôtures observées**, pas aux clôtures qualifiées
pour le score. Le panneau précise que **20 clôtures valides par robot** et
un historique vérifié sont nécessaires. La politique de risque n'a pas changé.

Compilation isolée : **0 erreur, 0 avertissement**. Suite complète :
**2 194 réussis, 10 ignorés**. Vérification du flux démo après le redémarrage
du seul pont Python : Gold 0 clôture, EUR/USD 1, GBP/USD 0 ; aucune n'est
présentée comme un score validé. Binaire démo et local identiques, SHA-256
`20fc426b3a3074a26d1cfb9dc247844901737c27478a8aa9daebeeb5508b17a5`.
MT5 et les trois exécutables des robots sont inchangés. Pour charger le
texte agrandi, rattacher l'indicateur sur le graphique dédié `AUDUSD.pro`.

## Reprise démo du 22 décembre

Le terminal a été fermé normalement puis relancé avec le profil `VigieDemo`.
Les journaux ont confirmé le chargement de `GoldForward` sur `GOLD.pro` M15,
`EURUSDForward` sur `EURUSD.pro` M15, et `GBPUSDForward` sur `GBPUSD.pro` M15.
L'Auto-trading est resté actif. La position EUR/USD déjà ouverte a conservé
son volume et ses protections chez le courtier ; aucun ordre de mise en
service n'a été envoyé. Les robots restent à leur réglage historique de
**1 % par robot**. Le **2 % partagé** est affiché en observation. Le garde
exécutable est un chantier distinct : [plan du garde](superpowers/plans/2026-12-22-forward-shared-risk-execution.md).

## Version 1.03 — risque par robot

- **Risque engagé** : estimation au stop des positions et des ordres en
  attente attribués au robot, en euros et en % de l'équité du relevé. Un risque
  incomplet reste « Inconnu ». De petites valeurs positives sont affichées
  `<0,01`, jamais sous la forme d'un faux zéro.
- **Part simulée** : cible du scénario à **2 % partagés**. Au départ neutre,
  `0,667 %` par robot est arrondi pour la lecture, pas un nouveau réglage d'EA.
- Les positions/ordres, le net clôturé et le compteur de clôtures restent
  visibles sous les deux mesures. La police du tableau reste de 18 px en
  standard et 16 px en compact. Si la hauteur manque, le calendrier puis
  les cartes globales cèdent la place à la dernière ligne complète du tableau.

L'indicateur accepte `PO_DASHBOARD_V1` (risque individuel « Inconnu ») puis
`PO_DASHBOARD_V2`. Rattacher **seulement** `PortfolioDashboard` sur
`AUDUSD.pro`. Confirmer la trace `VIGIE 1.03` et le nouveau `run_id`, puis
relancer le seul pont Python avec `--panel-version 2`, sans garder une
deuxième copie du pont en parallèle. Sans rattachement confirmé, conserver
la diffusion V1. Ni le rattachement ni le flux V2 n'activent le garde.

Vérification : **2 214 tests réussis, 10 ignorés**. Compilation isolée de
l'indicateur et de son banc : **0 erreur ni avertissement**. Le Testeur MT5
a validé les valeurs distinctes en V2, l'indisponibilité en V1, le rejet d'un
V2 incomplet et l'effacement des lignes pour un rapport indisponible. Sur une
copie isolée d'un relevé démo récent : trois lignes à `0,00 € · 0,00 %`, chacune
avec `0,667 % neutre` de part simulée.

L'aperçu fictif sur un graphique du laboratoire isolé a aussi été vérifié
par capture aux largeurs normale et compacte. Il a confirmé les deux mesures
lisibles et le remplacement d'un rapport périmé par l'avis d'indisponibilité.
Ce n'est pas une capture du compte démo d'exécution.

Le binaire final est installé sur disque sur le démo, SHA-256
`db9badf2b6a2fbdf49db990dcaa80d5ffca7c0103b03e85719405a30e6cd5b44`.
Le 23 décembre, la **1.03** a été confirmée sur `AUDUSD.pro` H1 et le pont
est passé en V2. Ceci est distinct de la [bascule du garde d'exécution](forward-shared-risk-execution.md)
sur le profil `VigiePartage2`. Le bandeau historique de simulation de la
Vigie n'est pas un témoin de l'état du garde installé sur les EA.
