import argparse
import json
import logging
from typing import cast

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import session_scope
from app.market_data.binance import BinanceMarketDataClient
from app.market_data.service import MarketDataService, SyncMode
from app.market_data.timeframes import validate_timeframe


def main() -> None:
    parser = argparse.ArgumentParser(description="BTCUSDC Binance Spot market-data maintenance")
    parser.add_argument("mode", choices=("backfill", "incremental", "repair"))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--timeframe")
    group.add_argument("--all", action="store_true", dest="all_timeframes")
    args = parser.parse_args()

    settings = get_settings()
    configure_logging(settings.log_level)
    timeframes = list(settings.configured_timeframes) if args.all_timeframes else [args.timeframe]
    for timeframe in timeframes:
        if timeframe is None:
            parser.error("timeframe is required")
        validate_timeframe(timeframe)

    with BinanceMarketDataClient(
        settings.binance_base_url,
        timeout_seconds=settings.binance_timeout_seconds,
        max_retries=settings.binance_max_retries,
    ) as client:
        for timeframe in timeframes:
            assert timeframe is not None
            with session_scope() as session:
                service = MarketDataService(session=session, client=client, symbol=settings.symbol)
                result = service.sync(timeframe=timeframe, mode=cast(SyncMode, args.mode))
                logging.getLogger(__name__).info("market_sync_completed result=%s", result)
                print(json.dumps(_result_dict(result), default=str, indent=2))


def _result_dict(result: object) -> dict[str, object]:
    fields = (
        "symbol",
        "timeframe",
        "mode",
        "pages",
        "inserted",
        "updated",
        "unchanged",
        "candle_count",
        "gap_count",
        "structural_gap_count",
        "unexpected_gap_count",
        "historical_complete",
        "first_open_time",
        "last_open_time",
    )
    return {field: getattr(result, field) for field in fields}


if __name__ == "__main__":
    main()
