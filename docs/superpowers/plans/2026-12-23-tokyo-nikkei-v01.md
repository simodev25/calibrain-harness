# Tokyo Nikkei v0.1 — plan de mise en paquet

> **Pour les agents :** utiliser `superpowers:executing-plans` pour la
> mise en paquet en ligne, sans développer une nouvelle variante.

**But :** livrer la variante protégée déjà passée dans le Testeur MT5 sous
un nom de version stable, avec ses paramètres et son résultat.

**Architecture :** aucun changement du code ou du binaire testé. Le dossier
associe, sans ZIP, le `.ex5` d'origine, ses deux sources, la configuration connue
`InpStop=true` et le rapport natif de cette même passe. Le numéro v0.1 est
celui du paquet, pas une modification du numéro interne du binaire.

**Outils :** Testeur MT5, rapport HTML et vérification Python.

**Référence :** [protocole natif](../specs/2026-12-23-usdjpy-nikkei-confirmation-mt5-design.md).

## Contraintes et points de revue

- Sélectionner la passe `stop20`, jamais le témoin sans stop. Le preset doit
  porter `InpStop=true` explicitement car le binaire d'origine a deux modes
  de test. L'EA refuse le mode graphique et l'optimisation.
- Ne changer que les chemins de référence de l'INI, pas le modèle, les prix,
  les horaires ou les paramètres chiffrés. Le chemin Expert doit viser le
  binaire livré dans le dossier. Comparer les sources et le binaire octet
  par octet.
- Ne rien installer, démarrer ou remplacer sur le terminal d'exécution. Ne
  pas déplacer cette stratégie dans le garde à trois EA. Ne pas publier de
  qualification rentable sur les résultats sous stress.

## Livraison

- [x] Rapprocher de nouveau le rapport `stop20` et ses 129 opérations.
- [x] Créer le dossier `mql5/releases/TokyoNikkei-v0.1/` et son `README.md`.
- [x] Vérifier l'intégrité du dossier, les sources et le binaire appariés,
  les paramètres de l'INI et le rapport de la passe protégée.

Ruling : livrer les fichiers individuellement, pas de ZIP, conformément au
choix explicite de l'utilisateur ; aucune modification d'exécution ou de
stratégie n'en découle.

Vérification : le contrôle de livraison échouait d'abord faute du fichier
`.ex5` ; il passe après création. Les onze empreintes, les quatre images du
rapport, le preset protégé et les 129 trades de la passe déjà exécutée ont
été vérifiés. Aucun nouveau backtest n'est présenté comme effectué.

Revue indépendante : aucun point bloquant. Le prérequis `OANDATMS-MT5`
(heure de Varsovie UTC+1/UTC+2) a été ajouté au guide et son empreinte mise
à jour. Binaire, sources, preset et rapport restent inchangés.
