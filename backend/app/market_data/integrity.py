from collections.abc import Iterable
from datetime import datetime

from app.market_data.domain import Gap
from app.market_data.timeframes import missing_slots_between, next_open_time, validate_timeframe


def find_gaps(open_times: Iterable[datetime], timeframe: str) -> list[Gap]:
    validate_timeframe(timeframe)
    gaps: list[Gap] = []
    previous: datetime | None = None

    for current in open_times:
        if previous is None:
            previous = current
            continue

        missing = missing_slots_between(previous, current, timeframe)
        if missing > 0:
            first_missing = next_open_time(previous, timeframe)
            last_missing = first_missing
            for _ in range(missing - 1):
                last_missing = next_open_time(last_missing, timeframe)
            gaps.append(
                Gap(
                    timeframe=timeframe,
                    after_open_time=previous,
                    before_open_time=current,
                    first_missing_open_time=first_missing,
                    last_missing_open_time=last_missing,
                    missing_candles=missing,
                )
            )
        previous = current

    return gaps


def total_missing_candles(gaps: Iterable[Gap]) -> int:
    return sum(gap.missing_candles for gap in gaps)
