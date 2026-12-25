# Tokyo Nikkei : backtest natif annuel du filtre dollar

- Fenêtre demandée au Testeur : **24/12/2025–24/12/2026 exclu**, même
  historique que la qualification annuelle de la v0.1. Rapporter le
  dernier tick réellement joué. Cette extension recouvre des dates déjà
  étudiées, notamment les six mois précédents : pas de réserve indépendante.
- Reprendre sans modification le banc et le [filtre dollar du test sur six
  mois](2026-12-23-tokyo-nikkei-residu-mt5-six-mois-design.md). Deux passes
  sur les mêmes données : **v0.1 protégée**, puis **v0.1 avec filtre**.
  Stop 20 pips, sortie après 15 minutes, pas de TP, 0,50 % nominal par
  entrée dans le Testeur, délai 100 ms et capital fictif de 10 000 USD.
  Aucune annonce ni retouche des tolérances de fraîcheur de 5 s et de
  synchronisation de 2 s. Pas de changement du code distribué v0.1.
- Vérifier la parité exacte du témoin avec le rapport annuel déjà livré,
  les dates et sens du signal, les 4 cotations de contrôle datées avant
  leurs bornes, le rapport HTML natif, les ordres et les deals. Séparer les
  signaux rejetés des cotations manquantes/désynchronisées. Comparer net,
  PF, **DD d'équité**, stress après une surcharge de 1,7 pip par trade,
  sous-périodes avant/depuis le 1er juillet et diagnostic hors 3 août.
- L'appariement additionnel aux lots du témoin sépare le choix de signal
  du changement de taille des positions. Ce calcul n'est pas un autre
  backtest MT5 ni une autre mesure de drawdown d'équité.

Aucun déploiement. Ni le relevé prospectif programmé, ni le démo, ni les
**2 % partagés** ne sont modifiés.
