# BTC Analytics

> **Prototype historique — développement arrêté.** Cette version est conservée comme référence pour les expérimentations d'analyse quantitative. La [V2](https://github.com/Ax07-AI/btc_analytics_v2) documente une refonte architecturale distincte.

Application locale d'analyse technique de Binance Spot `BTCUSDC`.

```text
Market Data → Indicators → Events + Patterns → Contexts / Sequences → Forward Outcomes
```

Aucune stratégie, aucun backtest, scanner, trade, position, PnL ou ML.

## Stack

Python 3.13 + FastAPI, SQLAlchemy/Alembic, PostgreSQL, Next.js/TypeScript, pnpm, shadcn/ui et TradingView Lightweight Charts™.

## État

- P2 Market Data : validé ;
- P3 Market UI : validé ;
- P4 Indicators & Events : validé ;
- P5 Chart Patterns : validé comme base expérimentale, tag `p5-chart-patterns` ;
- **P6A Forward Analysis Backend : implémenté, validation locale requise** ;
- P6B frontend : non commencé.

Voir `CURRENT_STATE.md`.

## API P6A

```text
POST /api/v1/analysis/resolve
POST /api/v1/analysis/resolve-sequence
POST /api/v1/analysis/forward
GET  /api/v1/analysis/runs/{run_key}
```

Exemple conceptuel : EMA20/50 cross up + RSI14 50..60 + pattern confirmé récemment → anchors figés → returns H=1/3/5/10/20, max upside/downside, time-to-extremes, first-hit et statistiques descriptives.

## Documentation P6A

- `docs/05_CONTEXTS_SEQUENCES.md`
- `docs/07_FORWARD_ANALYSIS.md`
- `docs/09_API_CONTRACT.md`
- `P6A_APPLY.md`

## Validation

```text
make backend-install
make migrate
make backend-check
```

P6A est backend-only. Aucun fichier frontend n'est modifié par ce lot.
