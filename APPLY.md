# P4.1 — Validation fix

Ce patch corrige uniquement les erreurs de validation rencontrées après P4 :

- ordre des imports Ruff dans `analysis.py`, `events/models.py`, `indicators/models.py`, `indicators/service.py` ;
- typage explicite de l’API `createSeriesMarkers` TradingView dans `TradingViewChart.tsx`.

## Application

Extraire le contenu du ZIP à la racine du dépôt en acceptant le remplacement des fichiers.

Puis exécuter :

```powershell
make backend-check
make frontend-check
```

Aucune migration supplémentaire n’est nécessaire.
