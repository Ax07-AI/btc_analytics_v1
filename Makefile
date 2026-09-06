ifeq ($(OS),Windows_NT)
SHELL := cmd.exe
COPY_ENV = if not exist .env copy .env.example .env >NUL
else
SHELL := /bin/sh
COPY_ENV = test -f .env || cp .env.example .env
endif

TIMEFRAME ?= 1h

.PHONY: setup env db-up db-down backend-install backend-dev backend-test backend-check migrate frontend-install frontend-ui-init frontend-dev frontend-check check market-backfill market-backfill-all market-sync market-sync-all market-sync-csv market-sync-csv-all market-csv-sync market-csv-sync-all market-repair market-repair-all market-fill-continuity market-fill-continuity-all analysis-build analysis-build-all patterns-build patterns-build-all patterns-calibrate patterns-calibrate-all zigzag-build zigzag-build-all

env:
	@$(COPY_ENV)

setup: env backend-install frontend-install

# Requires Docker or a compatible Compose implementation.
db-up: env
	docker compose up -d postgres

db-down:
	docker compose down

backend-install:
	cd backend && uv sync --all-groups

backend-dev: env
	cd backend && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

backend-test:
	cd backend && uv run pytest

backend-check:
	cd backend && uv run ruff check . && uv run mypy app && uv run pytest

migrate: env
	cd backend && uv run alembic upgrade head

market-backfill: env
	cd backend && uv run python -m app.market_data.cli backfill --timeframe $(TIMEFRAME)

market-backfill-all: env
	cd backend && uv run python -m app.market_data.cli backfill --all

market-sync: env
	cd backend && uv run python -m app.market_data.cli incremental --timeframe $(TIMEFRAME)

market-sync-all: env
	cd backend && uv run python -m app.market_data.cli incremental --all

market-csv-sync: env
	python scripts/sync_csv_candles.py --timeframe $(TIMEFRAME) --apply
	python scripts/fill_csv_gaps.py --timeframe $(TIMEFRAME) --apply

market-csv-sync-all: env
	python scripts/sync_csv_candles.py --all --apply
	python scripts/fill_csv_gaps.py --all --apply

market-sync-csv: env
	$(MAKE) market-sync TIMEFRAME=$(TIMEFRAME)
	$(MAKE) market-csv-sync TIMEFRAME=$(TIMEFRAME)

market-sync-csv-all: env
	$(MAKE) market-sync-all
	$(MAKE) market-csv-sync-all

market-repair: env
	cd backend && uv run python -m app.market_data.cli repair --timeframe $(TIMEFRAME)

market-repair-all: env
	cd backend && uv run python -m app.market_data.cli repair --all

market-fill-continuity: env
	cd backend && uv run python -m app.market_data.continuity_cli --timeframe $(TIMEFRAME)

market-fill-continuity-all: env
	cd backend && uv run python -m app.market_data.continuity_cli --all

analysis-build: env
	cd backend && uv run python -m app.indicators.cli --timeframe $(TIMEFRAME)

analysis-build-all: env
	cd backend && uv run python -m app.indicators.cli --all

patterns-build: env
	cd backend && uv run python -m app.patterns.cli --timeframe $(TIMEFRAME)

patterns-build-all: env
	cd backend && uv run python -m app.patterns.cli --all

patterns-calibrate: env
	cd backend && uv run python -m app.pattern_calibration.cli --timeframe $(TIMEFRAME)

patterns-calibrate-all: env
	cd backend && uv run python -m app.pattern_calibration.cli --all

zigzag-build: env
	cd backend && uv run python -m app.zigzag.cli --timeframe $(TIMEFRAME)

zigzag-build-all: env
	cd backend && uv run python -m app.zigzag.cli --all

frontend-install:
	cd frontend && pnpm install

frontend-ui-init:
	cd frontend && pnpm dlx shadcn@latest init

frontend-dev: env
	cd frontend && pnpm dev

frontend-check:
	cd frontend && pnpm lint && pnpm typecheck && pnpm build

check: backend-check frontend-check
