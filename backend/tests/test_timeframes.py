from datetime import UTC, datetime

import pytest

from app.market_data.timeframes import missing_slots_between, next_open_time, validate_timeframe


def test_monthly_timeframe_rolls_to_next_year() -> None:
    current = datetime(2026, 12, 1, tzinfo=UTC)
    assert next_open_time(current, "1M") == datetime(2027, 1, 1, tzinfo=UTC)


def test_missing_slots_for_fixed_timeframe() -> None:
    previous = datetime(2026, 9, 4, 10, 0, tzinfo=UTC)
    current = datetime(2026, 9, 4, 13, 0, tzinfo=UTC)
    assert missing_slots_between(previous, current, "1h") == 2


def test_timeframe_is_case_sensitive() -> None:
    with pytest.raises(ValueError):
        validate_timeframe("1H")
