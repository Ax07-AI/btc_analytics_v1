# Backend

FastAPI backend de l'application analytique BTCUSDC.

## Installation

```bash
uv sync --all-groups
```

## Migration

```bash
uv run alembic upgrade head
```

## Dev

```bash
uv run fastapi dev app/main.py --host 127.0.0.1 --port 8000
```

## Tests

```bash
uv run pytest
```

## Market data P2

```bash
uv run python -m app.market_data.cli backfill --timeframe 1d
uv run python -m app.market_data.cli incremental --timeframe 1d
uv run python -m app.market_data.cli repair --timeframe 1d
uv run python -m app.market_data.cli backfill --all
```

Les longs backfills sont préférés via CLI. L'API expose également `/api/v1/market/*`.
