# BTC Analytics

Application locale d'analyse technique de Binance Spot `BTCUSDC`.

Le projet est strictement analytique : il observe le marché, détecte des événements, contextualisera ensuite des séquences/patterns et mesurera ce qui s'est produit après. Il n'implémente ni stratégie, ni backtest, ni scanner, ni ML.

## Stack

- Python 3.13 + FastAPI ;
- SQLAlchemy + Alembic ;
- PostgreSQL ;
- Next.js + TypeScript ;
- pnpm ;
- shadcn/ui Base UI ;
- TradingView Lightweight Charts™.

## État

- P2 Market Data : validé ;
- P3 Market UI : validé ;
- P4 Indicators & Events : lot implémenté, validation locale requise avant tag.

Voir `CURRENT_STATE.md` pour la source de vérité opérationnelle.

## P4.v1

Indicateurs : SMA/EMA, RSI, Stoch RSI, ROC, MACD, ATR, Bollinger, ADX/DMI, Volume SMA/ratio, OBV, MFI, CMF, rolling VWAP, Donchian, rolling highs/lows et métriques dérivées.

Events : crosses EMA, close/EMA200, seuils RSI/MFI, MACD, ROC, ADX/DMI, Bollinger breaks, Donchian breaks et volume spike.

## Installation / validation P4

Après application du ZIP :

```text
make backend-install
make migrate
make backend-check
make frontend-check
make analysis-build TIMEFRAME=1d
```

Puis :

```text
make backend-dev
make frontend-dev
```

Frontend : `http://localhost:3000`  
Swagger : `http://localhost:8000/docs`

## Analysis API

```text
/api/v1/analysis/indicators/registry
/api/v1/analysis/events/registry
/api/v1/analysis/status?timeframe=1d
/api/v1/analysis/indicators?timeframe=1d
/api/v1/analysis/events?timeframe=1d
```

## Timeframes lourds

P4.v1 effectue un rebuild complet et déterministe du timeframe. Valider d'abord `1d`, puis mesurer `4h`/`1h`. Ne pas lancer automatiquement plusieurs millions de lignes `1m` avant benchmark local.

## Documentation

- `PROJECT.md` : vision/périmètre ;
- `ARCHITECTURE.md` : architecture ;
- `CURRENT_STATE.md` : état courant ;
- `ROADMAP.md` : phases ;
- `docs/03_INDICATORS.md` ;
- `docs/04_EVENTS.md` ;
- `P4_APPLY.md` : application du lot P4.
