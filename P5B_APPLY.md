# P5B — Application du lot frontend Pattern UI

Prérequis : P5A doit déjà être appliqué et `make patterns-build TIMEFRAME=1d` doit retourner `registry_version: p5.v2`.

## Contenu

P5B est **frontend uniquement**. Il ne modifie ni FastAPI, ni PostgreSQL, ni Alembic, ni le moteur P5.v2.

Fichiers principaux :

```text
frontend/src/components/market/MarketWorkspace.tsx
frontend/src/components/market/TradingViewChart.tsx
frontend/src/lib/patterns/pattern-ui.ts
docs/CHART_PATTERN_UI.md
CURRENT_STATE.md
README.md
ROADMAP.md
```

## Installation

Extraire le contenu du ZIP à la racine du dépôt en acceptant le remplacement des fichiers.

Puis :

```powershell
make frontend-check
```

Démarrer ensuite :

```powershell
make backend-dev
make frontend-dev
```

## Validation recommandée

Sur `1d` :

- confirmé uniquement par défaut ;
- qualité minimale 70 ;
- maximum 6 overlays ;
- sélection d'un pattern -> zoom automatique + une seule figure ;
- pivots constitutifs visibles automatiquement en focus ;
- détails P5.v2 lisibles ;
- `Quitter le focus` restaure la vue filtrée.

Répéter ensuite sur `4h` et `1h` après calcul des patterns correspondants.

## Git

Ne taguer P5 qu'après validation visuelle P5A + P5B :

```powershell
git add .
git commit -m "feat: improve chart pattern methodology and focused UI"
git tag p5-chart-patterns
```
