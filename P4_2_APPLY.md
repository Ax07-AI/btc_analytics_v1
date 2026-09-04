# P4.2 — Chart toggle + marker selection

Ce patch s'applique par-dessus P4 + P4.1.

## Contenu

- corrige le chart noir après activation/désactivation d'un indicateur ;
- le chart est réhydraté immédiatement après sa recréation, sans requête réseau ni bouton `Recharger` ;
- ajoute une sélection individuelle des markers ;
- seuls les markers dont les indicateurs nécessaires sont actuellement affichés sont proposés ;
- les boutons `Tous` / `Aucun` agissent uniquement sur les markers actuellement pertinents ;
- la sélection d'un marker est mémorisée lorsque son indicateur est temporairement masqué ;
- le compteur de bas de page distingue les markers affichés du nombre total d'events chargés.

## Mapping UI P4.2

- EMA20 + EMA50 -> crosses EMA20/50 ;
- EMA50 + EMA200 -> crosses EMA50/200 ;
- EMA200 -> crosses prix/EMA200 ;
- RSI -> seuils/crosses RSI ;
- MACD -> crosses signal + histogramme zéro ;
- Bollinger -> breaks bandes haute/basse ;
- Donchian -> breaks haut/bas.

Les events ADX/DMI, ROC, volume et MFI restent calculés et disponibles par API, mais ne sont pas proposés comme markers contextuels tant que leurs indicateurs n'ont pas de contrôle d'affichage dédié dans le chart.

## Installation

Extraire le contenu du dossier `btc_analytics_p4_2_chart_markers` à la racine du dépôt puis :

```powershell
make frontend-check
```

Ensuite lancer backend + frontend et vérifier :

1. cliquer plusieurs fois sur EMA/Bollinger/Donchian/RSI/MACD : les chandeliers doivent rester visibles immédiatement ;
2. activer `Markers` ;
3. vérifier que la liste de markers évolue avec les indicateurs sélectionnés ;
4. désactiver un marker précis : seul ce type disparaît ;
5. utiliser `Tous` / `Aucun` ;
6. changer de timeframe puis revenir : aucun rechargement manuel ne doit être nécessaire.
