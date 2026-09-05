import argparse
import json
from dataclasses import asdict

from app.core.config import get_settings
from app.db.session import get_session_factory
from app.market_data.timeframes import validate_timeframe
from app.pattern_calibration.service import PatternCalibrationService


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build P8 pattern calibration diagnostics for BTCUSDC."
    )
    parser.add_argument("--timeframe")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    settings = get_settings()
    timeframes = list(settings.configured_timeframes) if args.all else [args.timeframe]
    if not args.all and not args.timeframe:
        parser.error("--timeframe is required unless --all is used")

    with get_session_factory()() as session:
        for timeframe in timeframes:
            if timeframe is None:
                continue
            validate_timeframe(timeframe)
            result = PatternCalibrationService(
                session=session,
                symbol=settings.symbol,
            ).rebuild(timeframe=timeframe)
            print(json.dumps(asdict(result), default=str, indent=2))


if __name__ == "__main__":
    main()
