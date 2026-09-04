# Frontend

## Stack canonique

- Next.js + TypeScript ;
- pnpm uniquement ;
- shadcn/ui Base UI pour l'interface ;
- TradingView Lightweight Charts™ pour le graphique marché.

Le frontend ne contacte jamais Binance directement. FastAPI est la seule source de données marché de l'interface.

## P3 — Market UI

### Flux

```text
PostgreSQL
   ↓
FastAPI /api/v1/market/*
   ↓
frontend market API adapter
   ↓
MarketWorkspace
   ↓
TradingViewChart
```

### Responsabilités

`src/lib/market/api.ts`

- transport HTTP ;
- sérialisation des query params ;
- erreurs API.

`src/lib/market/types.ts`

- contrats TypeScript correspondant aux réponses P2/P2.2.

`src/components/market/MarketWorkspace.tsx`

- sélection timeframe ;
- états loading/error/empty ;
- chargement initial et progressif ;
- résumé de couverture ;
- inspection OHLC/provenance.

`src/components/market/TradingViewChart.tsx`

- création/destruction du chart ;
- série candlestick ;
- série volume ;
- crosshair ;
- aucune requête HTTP ;
- aucune logique métier analytique.

## Fenêtres de données

Le navigateur ne doit pas demander tout l'historique `1m` en une seule fois.

P3 utilise :

- 1200 bougies pour la fenêtre initiale ;
- des lots précédents de 1200 bougies à la demande ;
- `last_closed_open_time` de `/market/timeframes` pour ancrer la fenêtre la plus récente.

Le backend conserve l'historique complet ; le frontend n'en matérialise qu'une fenêtre utile.

## Provenance

Le graphique peut mélanger les bougies `native` et `synthetic_proxy` afin de préserver la continuité de prix, mais l'interface doit toujours pouvoir montrer la provenance de la bougie inspectée.

P3 n'altère pas visuellement les chandeliers proxy : la provenance est présentée dans l'inspecteur et les compteurs. Une future décision UI pourra ajouter une zone/annotation spécifique sans changer le contrat métier.

## Timeframes

La liste affichée provient de `/market/timeframes`. Un timeframe configuré mais non backfillé reste visible avec l'état `vide`.

## TradingView

TradingView Lightweight Charts™ reste un adaptateur de visualisation. Les concepts `marker`, `indicator` et `pattern` n'appartiennent pas au composant chart et seront ajoutés dans des couches dédiées lors des phases suivantes.

## Validation P3

```text
pnpm lint
pnpm typecheck
pnpm build
```

Puis validation visuelle sur `http://localhost:3000` avec FastAPI démarré.


## P4 — couche analytique du chart

La page Market charge candles, indicator snapshots et events pour la même fenêtre temporelle. Elle propose des toggles pour EMA20/50/200, Bollinger, Donchian, RSI, MACD et markers. RSI et MACD utilisent les panes natives Lightweight Charts 5.2 ; les events utilisent `createSeriesMarkers`.

Le frontend ne calcule ni EMA, ni RSI, ni règle d'event. Il ne fait que projeter les contrats FastAPI.
