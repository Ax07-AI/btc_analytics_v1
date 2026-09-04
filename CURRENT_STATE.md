# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P2.2 — Market Data continuity`.
- **Statut** : code prêt ; validation locale du remplissage synthétique à effectuer avant P3.
- **Instrument canonique** : Binance Spot `BTCUSDC`.
- **Backend** : FastAPI + SQLAlchemy + Alembic.
- **Frontend** : Next.js + TypeScript + pnpm + shadcn/ui + TradingView Lightweight Charts™.
- **Base** : PostgreSQL local via Compose.
- **Indicateurs / events / patterns / forward analysis** : non implémentés volontairement.

## Market Data disponible

P2 fournit : backfill Binance, sync incrémentale, idempotence, gaps, repair, API et couverture par timeframe.

P2.1 distingue les gaps `structural` des gaps `unexpected`.

P2.2 ajoute une continuité contrôlée pour le trou historique BTCUSDC :

- proxy : `BTCBUSD` ;
- source d'archive : Binance Data Vision ;
- checksum SHA-256 vérifié ;
- provenance persistée : `native` / `synthetic_proxy` ;
- `source_symbol=BTCBUSD` sur les bougies reconstruites ;
- priorité absolue aux bougies natives ;
- compteurs `native_candle_count` et `synthetic_candle_count` ;
- filtre API par provenance.

## Migrations

- `0001_bootstrap`
- `0002_market_data`
- `0003_structural_gaps`
- `0004_candle_provenance`

## Commandes de validation locale

```text
make migrate
make backend-check
make market-fill-continuity TIMEFRAME=1d
```

Résultat attendu pour `1d` après P2.2 :

```text
gap_count = 0
structural_gap_count = 0
unexpected_gap_count = 0
synthetic_candle_count = 163
```

Puis vérifier :

```text
GET /api/v1/market/timeframes
GET /api/v1/market/candles?timeframe=1d&from=2022-09-28T00:00:00Z&to=2023-03-13T00:00:00Z&limit=500
GET /api/v1/market/candles?timeframe=1d&provenance=synthetic_proxy&limit=500
GET /api/v1/market/gaps?timeframe=1d
```

## Caveat analytique obligatoire

Une bougie `synthetic_proxy` n'est pas une transaction native BTCUSDC. Son prix et son activité viennent de BTCBUSD sous l'hypothèse de continuité 1:1 BUSD/USDC utilisée par Binance pendant cette période. Les futurs indicateurs basés uniquement sur le prix peuvent choisir de l'inclure ; les analyses de volume devront traiter explicitement cette provenance.

## Prochaine phase après validation

`P3 — Visualisation des chandeliers` : chargement FastAPI, TradingView Lightweight Charts, sélection timeframe shadcn/ui, volume et chargement progressif.

## Interdictions de scope

Ne pas introduire : stratégie, backtest, scanner, position, trade, PnL, ML ou signal d'achat/vente.
