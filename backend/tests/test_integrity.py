from datetime import UTC, datetime

from app.market_data.integrity import find_gaps, total_missing_candles


def test_find_gaps_reports_missing_candles() -> None:
    opens = [
        datetime(2026, 9, 4, 10, 0, tzinfo=UTC),
        datetime(2026, 9, 4, 11, 0, tzinfo=UTC),
        datetime(2026, 9, 4, 14, 0, tzinfo=UTC),
    ]

    gaps = find_gaps(opens, "1h")

    assert len(gaps) == 1
    assert gaps[0].first_missing_open_time == datetime(2026, 9, 4, 12, 0, tzinfo=UTC)
    assert gaps[0].last_missing_open_time == datetime(2026, 9, 4, 13, 0, tzinfo=UTC)
    assert gaps[0].missing_candles == 2
    assert total_missing_candles(gaps) == 2
