# P3 — Application du lot Market UI

Ce ZIP est un **overlay** à appliquer sur le dépôt déjà validé/tagué `p2-market-data`.

## Pré-requis

- P2/P2.2 validé ;
- migration `0004_candle_provenance` appliquée ;
- au moins un timeframe contient des bougies (le `1d` suffit pour la validation P3) ;
- frontend déjà initialisé avec pnpm + shadcn/ui Base UI ;
- composants shadcn déjà présents : `button`, `card`, `separator`.

Le lot n'ajoute aucune dépendance npm/pnpm et ne modifie aucun fichier `src/components/ui/*`.

## Application

Extraire le contenu du ZIP à la racine du dépôt en acceptant le remplacement des fichiers concernés.

Le lot remplace/ajoute principalement :

```text
frontend/src/app/page.tsx
frontend/src/components/market/MarketWorkspace.tsx
frontend/src/components/market/TradingViewChart.tsx
frontend/src/lib/config.ts
frontend/src/lib/market/api.ts
frontend/src/lib/market/timeframes.ts
frontend/src/lib/market/types.ts
CURRENT_STATE.md
README.md
ROADMAP.md
ARCHITECTURE.md
docs/10_FRONTEND.md
```

## Validation

Terminal backend :

```text
make backend-dev
```

Terminal frontend :

```text
make frontend-install
make frontend-check
make frontend-dev
```

Puis ouvrir :

```text
http://localhost:3000
```

Attendu :

- BTCUSDC affiché ;
- le timeframe ayant des données est sélectionné automatiquement ;
- chandeliers TradingView visibles ;
- histogramme de volume visible ;
- OHLC/volume/UTC/provenance se mettent à jour au survol ;
- changement de timeframe fonctionnel ;
- état `vide` explicite pour un timeframe non backfillé ;
- bouton `Charger plus ancien` récupère un lot précédent ;
- les bougies `synthetic_proxy` restent inspectables via le champ provenance ;
- les compteurs de gaps déjà calculés dans `market_data_coverage` sont affichés dans le résumé ;
- aucune logique d'indicateur, event ou pattern n'est introduite.

## API utilisée

```text
GET /api/v1/market/timeframes
GET /api/v1/market/candles
```

Le frontend ne contacte jamais Binance directement.

## Git après validation

```text
git add .
git commit -m "feat: add BTCUSDC market chart UI"
git tag p3-market-ui
```
