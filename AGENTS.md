# Agent entry point

Before changing this repository, read in this order:

1. `PROJECT.md`
2. `CURRENT_STATE.md`
3. `ROADMAP.md`
4. `ARCHITECTURE.md`
5. `AI_INSTRUCTIONS.md`
6. the relevant `docs/*` domain document
7. `docs/DECISIONS.md`

Canonical V1 instrument: **Binance Spot BTCUSDC**.

The project is analytical only. Do not introduce trading strategies, backtesting, positions, PnL, scanners, machine learning or price prediction.

The charting library decision is **TradingView Lightweight Charts™**. Events and pattern transitions remain domain objects; chart markers/annotations are UI projections only.

At the end of a meaningful change, update `CURRENT_STATE.md` and any affected decision/ADR.
