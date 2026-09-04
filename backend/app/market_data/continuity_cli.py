import argparse
import json
import logging
from dataclasses import asdict

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import session_scope
from app.market_data.continuity import MarketContinuityService
from app.market_data.timeframes import validate_timeframe
from app.market_data.vision import BinanceVisionArchiveClient


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Fill known BTCUSDC structural gaps with explicitly marked "
            "Binance proxy candles"
        )
    )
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

    with BinanceVisionArchiveClient(
        settings.binance_vision_base_url,
        timeout_seconds=settings.binance_timeout_seconds,
        max_retries=settings.binance_max_retries,
        verify_checksum=True,
    ) as archive_client:
        for timeframe in timeframes:
            assert timeframe is not None
            with session_scope() as session:
                service = MarketContinuityService(
                    session=session,
                    archive_client=archive_client,
                    symbol=settings.symbol,
                )
                result = service.fill(timeframe=timeframe)
                logging.getLogger(__name__).info("market_continuity_completed result=%s", result)
                print(json.dumps(asdict(result), default=str, indent=2))


if __name__ == "__main__":
    main()
