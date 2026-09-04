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
- P4 Indicators & Events : backend P4.v1 implémenté ; P4.3 complète l'interface des indicateurs avant P5.

Voir `CURRENT_STATE.md` pour la source de vérité opérationnelle.

## P4.v1 — moteur analytique

Indicateurs : SMA/EMA, RSI, Stoch RSI, ROC, MACD, ATR, Bollinger, ADX/DMI, Volume SMA/ratio, OBV, MFI, CMF, rolling VWAP, Donchian, rolling highs/lows et métriques dérivées.

Events : crosses EMA, prix/EMA200, seuils RSI/MFI, MACD, ROC, ADX/DMI, Bollinger breaks, Donchian breaks et volume spike.

## P4.3 — Indicator UI

L'interface expose maintenant les séries calculées par P4 avec des contrôles regroupés :

- tendance ;
- momentum ;
- volatilité ;
- force ;
- volume ;
- structure.

Chaque série est activable individuellement. Les oscillateurs créent des panes TradingView à la demande. Les registries FastAPI fournissent les libellés canoniques. Les markers proposés dépendent des indicateurs réellement affichés.

La configuration de chart purement visuelle est centralisée dans :

```text
frontend/src/lib/analysis/indicator-ui.ts
```

Aucun indicateur n'est recalculé dans Next.js.

## Validation P4.3

Après application du ZIP :

```text
make frontend-check
make backend-dev
make frontend-dev
```

Frontend : `http://localhost:3000`  
Swagger : `http://localhost:8000/docs`

Voir `P4_3_APPLY.md` pour la checklist complète.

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
