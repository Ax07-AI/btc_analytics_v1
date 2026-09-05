# BTC Analytics

Application locale d'analyse technique de Binance Spot `BTCUSDC`.

Le projet est strictement analytique : il observe le marché, calcule des indicateurs, détecte des événements et figures chartistes, puis permettra de mesurer ce qui se produit après des contextes/séquences. Il n'implémente ni stratégie, ni backtest, ni scanner, ni ML.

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
- P3 Market UI : validé fonctionnellement ;
- P4 Indicators & Events : validé, tag `p4-indicators-events` ;
- P5A Chart Pattern Methodology & Backend : P5.v2 implémenté, validation locale requise ; P5B UI à venir.

Voir `CURRENT_STATE.md`.

## Moteur analytique

### P4.v1

Indicateurs : SMA/EMA, RSI, Stoch RSI, ROC, MACD, ATR, Bollinger, ADX/DMI, volume, OBV, MFI, CMF, rolling VWAP, Donchian, rolling highs/lows et métriques dérivées.

Events : croisements/seuils/breakouts techniques descriptifs, affichables comme markers contextuels.

### P5.v2

Pivots causaux et figures :

- double top/bottom ;
- head & shoulders / inverse ;
- triangles ascendant/descendant/symétrique ;
- rising/falling wedges ;
- canaux ascendant/descendant ;
- range.

Chaque pattern conserve sa géométrie et ses transitions `forming`, `confirmed`, `failed`, `invalidated`. P5.v2 ajoute normalisation ATR, tendance préalable, qualité de trendline, contraction/stabilité, invalidation par réintégration et `quality_score`.

## Commandes principales

```text
make db-up
make migrate
make backend-check
make frontend-check

make market-backfill TIMEFRAME=1d
make analysis-build TIMEFRAME=1d
make patterns-build TIMEFRAME=1d

make backend-dev
make frontend-dev
```

## API

Market :

```text
/api/v1/market/timeframes
/api/v1/market/candles
```

Indicators/events :

```text
/api/v1/analysis/indicators/registry
/api/v1/analysis/events/registry
/api/v1/analysis/status?timeframe=1d
/api/v1/analysis/indicators?timeframe=1d
/api/v1/analysis/events?timeframe=1d
```

Patterns :

```text
/api/v1/patterns/registry
/api/v1/patterns/status?timeframe=1d
/api/v1/patterns/pivots?timeframe=1d
/api/v1/patterns?timeframe=1d
/api/v1/patterns/transitions?timeframe=1d
```

## Validation P5A

Voir `P5A_APPLY.md` et `docs/CHART_PATTERN_METHODOLOGY.md`.

Commencer par `1d`. Le rendu frontend sera repris séparément dans P5B après validation du moteur P5.v2.


## P5B — Pattern UI

Le rendu des figures suit désormais `docs/CHART_PATTERN_UI.md` : confirmé uniquement par défaut, seuil de qualité, maximum 6 overlays, mode focus avec zoom automatique et pivots constitutifs.
