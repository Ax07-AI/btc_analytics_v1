import argparse
import json
import logging
from dataclasses import asdict

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import session_scope
from app.indicators.service import AnalysisBuildService
from app.market_data.timeframes import validate_timeframe

logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build canonical indicators and technical events.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--timeframe")
    group.add_argument("--all", action="store_true")
    args = parser.parse_args()

    settings = get_settings()
    configure_logging(settings.log_level)
    timeframes = list(settings.configured_timeframes) if args.all else [str(args.timeframe)]
    for timeframe in timeframes:
        validate_timeframe(timeframe)
        with session_scope() as session:
            result = AnalysisBuildService(session=session, symbol=settings.symbol).rebuild(
                timeframe=timeframe
            )
        logger.info("analysis_build_completed result=%s", result)
        print(json.dumps(asdict(result), indent=2, default=str))


if __name__ == "__main__":
    main()
